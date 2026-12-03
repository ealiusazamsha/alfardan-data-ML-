-- Separate source-scoped operational observations from authoritative ledgers.
CREATE TABLE engineering.raw_object (
 batch_id bigint PRIMARY KEY REFERENCES engineering.ingestion_batch,
 content bytea NOT NULL CHECK(octet_length(content) BETWEEN 1 AND 10485760)
);
CREATE TABLE engineering.operational_observation (
 dataset_id bigint NOT NULL REFERENCES engineering.dataset,
 external_key text NOT NULL CHECK(length(external_key) BETWEEN 1 AND 128),
 unit_id bigint NOT NULL REFERENCES core.business_unit,
 location_id bigint NOT NULL REFERENCES core.location,
 day date NOT NULL,
 domain text NOT NULL CHECK(domain IN ('vehicle_sales','room_occupancy')),
 units integer NOT NULL CHECK(units>=0),
 capacity integer,
 revenue_qar numeric(18,2) NOT NULL CHECK(revenue_qar>=0),
 batch_id bigint NOT NULL,
 row_no bigint NOT NULL,
 PRIMARY KEY(dataset_id,external_key),
 UNIQUE(batch_id,row_no),
 FOREIGN KEY(batch_id,row_no) REFERENCES engineering.raw_record(batch_id,row_no),
 CHECK((domain='vehicle_sales' AND capacity IS NULL AND units=1)
 OR (domain='room_occupancy' AND capacity IS NOT NULL AND capacity>=units)),
 CHECK(units>0 OR revenue_qar=0)
);
CREATE INDEX operational_unit_day ON engineering.operational_observation(dataset_id,unit_id,day);
CREATE FUNCTION engineering.guard_observation_location() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM core.location WHERE id=NEW.location_id AND unit_id=NEW.unit_id)
 THEN RAISE EXCEPTION 'Location does not belong to unit' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER operational_location BEFORE INSERT ON engineering.operational_observation
 FOR EACH ROW EXECUTE FUNCTION engineering.guard_observation_location();
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['raw_object','operational_observation'] LOOP
 EXECUTE format('CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON engineering.%I FOR EACH ROW EXECUTE FUNCTION governance.reject_mutation()',t);
 EXECUTE format('CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON engineering.%I FOR EACH STATEMENT EXECUTE FUNCTION governance.reject_mutation()',t);
 END LOOP;
END $$;
CREATE VIEW analytics.ingested_operational_daily AS
 SELECT dataset_id,unit_id,location_id,day,domain,count(*) AS observations,
 sum(units) AS units,sum(capacity) AS capacity,sum(revenue_qar) AS revenue_qar,
 CASE WHEN domain='room_occupancy' THEN sum(units)::numeric/NULLIF(sum(capacity),0) END AS occupancy_ratio
 FROM engineering.operational_observation GROUP BY 1,2,3,4,5;
-- No read grants: source-level authorization must precede external API exposure.
