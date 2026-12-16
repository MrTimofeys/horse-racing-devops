--liquibase formatted sql
--changeset skachki:002-index-race-distance
CREATE INDEX ix_races_distance_m ON public.races (distance_m);
