-- Immutable accepted revenue observations, separate from operational ledgers.
CREATE TABLE engineering.revenue_observation (
 dataset_id bigint NOT NULL REFERENCES engineering.dataset,
 external_key text NOT NULL CHECK(length(external_key) BETWEEN 1 AND 128),
 unit_id bigint NOT NULL REFERENCES core.business_unit,
 day date NOT NULL,
 actual_qar numeric(18,2) NOT NULL CHECK(actual_qar>=0),
 forecast_qar numeric(18,2) NOT NULL CHECK(forecast_qar>=0),
 batch_id bigint NOT NULL,
 row_no bigint NOT NULL,
 PRIMARY KEY(dataset_id,external_key),
 UNIQUE(batch_id,row_no),
 FOREIGN KEY(batch_id,row_no) REFERENCES engineering.raw_record(batch_id,row_no)
);
CREATE INDEX revenue_observation_unit_day ON engineering.revenue_observation(unit_id,day);
CREATE TRIGGER immutable_revenue BEFORE UPDATE OR DELETE ON engineering.revenue_observation
 FOR EACH ROW EXECUTE FUNCTION governance.reject_mutation();
CREATE TRIGGER immutable_revenue_truncate BEFORE TRUNCATE ON engineering.revenue_observation
 FOR EACH STATEMENT EXECUTE FUNCTION governance.reject_mutation();
CREATE VIEW analytics.ingested_revenue_monthly AS
 SELECT dataset_id,unit_id,date_trunc('month',day::timestamp)::date AS month,
 count(*) AS observations,sum(actual_qar) AS actual_qar,sum(forecast_qar) AS forecast_qar
 FROM engineering.revenue_observation GROUP BY 1,2,3;
-- Not granted to scoped readers until dataset-level access rules are implemented.
