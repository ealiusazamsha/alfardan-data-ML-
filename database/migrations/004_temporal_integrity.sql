-- Migration 004: temporal and allocation integrity, additive to 001–003.
-- A vehicle is allocated at most once in this first-sale pilot. Resale requires
-- a separate approved lifecycle design, not deletion of historical sale lines.
ALTER TABLE automotive.sale_line ADD CONSTRAINT one_first_sale_per_vehicle UNIQUE(vehicle_id);

-- Serialize room-night and reservation date changes through a parent row UPDATE.
-- Touching the parent creates a new row version, avoiding stale-snapshot writes
-- at REPEATABLE READ (which may instead raise serialization failure).
CREATE FUNCTION hospitality.check_room_night_dates() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE a date; d date;
BEGIN
 IF NEW.reservation_id IS NULL THEN RETURN NEW; END IF;
 UPDATE hospitality.reservation SET arrival=arrival
 WHERE id=NEW.reservation_id RETURNING arrival,departure INTO a,d;
 IF NOT FOUND THEN
   RAISE EXCEPTION 'Reservation not found' USING ERRCODE='23503';
 END IF;
 IF NEW.day<a OR NEW.day>=d THEN
   RAISE EXCEPTION 'Room night outside reservation dates' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER room_night_dates BEFORE INSERT OR UPDATE OF reservation_id,day
ON hospitality.room_night FOR EACH ROW EXECUTE FUNCTION hospitality.check_room_night_dates();
CREATE FUNCTION hospitality.guard_reservation_dates() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.arrival IS DISTINCT FROM OLD.arrival OR NEW.departure IS DISTINCT FROM OLD.departure THEN
   IF EXISTS(SELECT 1 FROM hospitality.room_night n WHERE n.reservation_id=OLD.id
     AND (n.day<NEW.arrival OR n.day>=NEW.departure)) THEN
     RAISE EXCEPTION 'Reservation date change excludes existing nights' USING ERRCODE='23514';
   END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER reservation_dates BEFORE UPDATE OF arrival,departure ON hospitality.reservation
FOR EACH ROW EXECUTE FUNCTION hospitality.guard_reservation_dates();
-- Validate preexisting data as triggers are not retrospective.
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM hospitality.room_night n JOIN hospitality.reservation r
 ON r.id=n.reservation_id WHERE n.day<r.arrival OR n.day>=r.departure) THEN
 RAISE EXCEPTION 'Existing room nights violate reservation dates' USING ERRCODE='23514';
 END IF;
END $$;
CREATE INDEX room_night_reservation_idx ON hospitality.room_night(reservation_id);
-- Quality outcome cannot contradict its own count.
ALTER TABLE engineering.quality_result ADD CONSTRAINT quality_count_consistent
CHECK(passed=(failed_count=0));
-- Interval bounds are either both supplied or both missing.
ALTER TABLE ml.prediction ADD CONSTRAINT paired_prediction_bounds
CHECK((lower_bound IS NULL)=(upper_bound IS NULL));
