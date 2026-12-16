"""Дополнительные юнит- и интеграционные проверки для ЛР7."""

import pytest
from sqlalchemy import select

from app.models import Horse, Jockey, Race, RaceResult
from app.utils import ValidationError, format_place, parse_race_time, require_text


class TestFormattingAndValidation:
    @pytest.mark.parametrize(("place", "label"), [(2, "2-е место"), (20, "20-е место")])
    def test_place_label_at_uncovered_positions(self, place, label):
        assert format_place(place) == label

    def test_race_time_accepts_one_decimal_and_surrounding_spaces(self):
        assert parse_race_time("  1:02,4  ") == pytest.approx(62.4)

    def test_race_time_rejects_sixty_seconds_with_explicit_minutes(self):
        with pytest.raises(ValidationError, match="Число секунд должно быть меньше 60"):
            parse_race_time("1:60,00")

    def test_required_text_applies_length_limit_after_trimming(self):
        assert require_text("  Гроза  ", field="Кличка", max_length=5) == "Гроза"

    def test_required_text_rejects_value_above_length_limit(self):
        with pytest.raises(ValidationError, match="не должно превышать 5 символов"):
            require_text("Молния", field="Кличка", max_length=5)


class TestReferenceDataAndRaceResults:
    def test_jockey_address_is_saved_without_surrounding_spaces(self, admin, db):
        name = "Жокей ЛР7 с адресом"
        response = admin.post(
            "/jockeys/new",
            data={"name": name, "address": "  Москва, ул. Скаковая, 1  ", "age": "25", "rating": "45"},
            follow_redirects=False,
        )

        assert response.status_code == 303
        jockey = db.scalars(select(Jockey).where(Jockey.name == name)).one()
        assert jockey.address == "Москва, ул. Скаковая, 1"

    def test_jockey_with_overlong_address_is_not_created(self, admin, db):
        name = "Жокей ЛР7 с длинным адресом"
        response = admin.post(
            "/jockeys/new",
            data={"name": name, "address": "А" * 256, "age": "25", "rating": "45"},
        )

        assert response.status_code == 400
        assert "не должно превышать 255 символов" in response.text
        assert db.scalars(select(Jockey.id).where(Jockey.name == name)).first() is None

    def test_horse_with_malformed_owner_id_is_not_created(self, admin, db):
        name = "Лошадь ЛР7 с ошибкой владельца"
        response = admin.post(
            "/horses/new",
            data={"name": name, "sex": "кобыла", "age": "4", "owner_id": "не число"},
        )

        assert response.status_code == 400
        assert "Некорректный владелец" in response.text
        assert db.scalars(select(Horse.id).where(Horse.name == name)).first() is None

    def test_result_cannot_be_updated_through_another_race(self, admin, db):
        result = db.scalars(
            select(RaceResult).where(RaceResult.place.is_not(None)).order_by(RaceResult.id)
        ).first()
        other_race_id = db.scalars(select(Race.id).where(Race.id != result.race_id)).first()
        original_result = (result.place, result.finish_time_seconds, result.comment)

        response = admin.post(
            f"/races/{other_race_id}/results/{result.id}",
            data={"place": "99", "finish_time": "1:00,00", "comment": "Обновление ЛР7"},
        )

        assert response.status_code == 404
        db.refresh(result)
        assert (result.place, result.finish_time_seconds, result.comment) == original_result
