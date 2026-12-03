-- External signals and documents remain source-scoped, pending review.
CREATE TABLE engineering.external_signal (
 dataset_id bigint NOT NULL REFERENCES engineering.dataset,
 external_key text NOT NULL,
 unit_id bigint NOT NULL REFERENCES core.business_unit,
 observed_at timestamptz NOT NULL,
 title text NOT NULL CHECK(length(title) BETWEEN 1 AND 500),
 source_url text NOT NULL,
 latitude numeric NOT NULL CHECK(latitude BETWEEN -90 AND 90),
 longitude numeric NOT NULL CHECK(longitude BETWEEN -180 AND 180),
 severity integer NOT NULL CHECK(severity BETWEEN 1 AND 5),
 probability numeric NOT NULL CHECK(probability BETWEEN 0 AND 1),
 exposure_qar numeric(18,2) NOT NULL CHECK(exposure_qar>=0),
 batch_id bigint NOT NULL,row_no bigint NOT NULL,
 PRIMARY KEY(dataset_id,external_key),UNIQUE(batch_id,row_no),
 FOREIGN KEY(batch_id,row_no) REFERENCES engineering.raw_record(batch_id,row_no)
);
CREATE TABLE engineering.document_origin (
 document_id bigint PRIMARY KEY REFERENCES knowledge.document,
 dataset_id bigint NOT NULL REFERENCES engineering.dataset,
 batch_id bigint NOT NULL,row_no bigint NOT NULL,
 UNIQUE(batch_id,row_no),
 FOREIGN KEY(batch_id,row_no) REFERENCES engineering.raw_record(batch_id,row_no)
);
CREATE INDEX external_signal_scope ON engineering.external_signal(dataset_id,unit_id,observed_at);
CREATE VIEW analytics.ingested_risk_daily AS SELECT dataset_id,unit_id,
 (observed_at AT TIME ZONE 'Asia/Qatar')::date AS day,count(*) AS signals,
 count(*) FILTER(WHERE severity>=4) AS high_severity_signals,
 sum(exposure_qar*probability) AS illustrative_weighted_exposure_qar
 FROM engineering.external_signal GROUP BY 1,2,3;
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['external_signal','document_origin'] LOOP
 EXECUTE format('CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON engineering.%I FOR EACH ROW EXECUTE FUNCTION governance.reject_mutation()',t);
 EXECUTE format('CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON engineering.%I FOR EACH STATEMENT EXECUTE FUNCTION governance.reject_mutation()',t);
 END LOOP;
END $$;
-- No grants on source observations; existing knowledge policies govern approved documents.
