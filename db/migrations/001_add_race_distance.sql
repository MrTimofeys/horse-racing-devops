ALTER TABLE public.races
    ADD COLUMN distance_m integer,
    ADD CONSTRAINT ck_races_distance_m CHECK (distance_m > 0);
