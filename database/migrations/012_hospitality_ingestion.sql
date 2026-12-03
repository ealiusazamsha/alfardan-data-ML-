-- Source-local hospitality facts, distinct from canonical reservations and orders.
CREATE TABLE engineering.hospitality_observation (
 dataset_id bigint NOT NULL REFERENCES engineering.dataset,
 external_key text NOT NULL CHECK(length(external_key) BETWEEN 1 AND 128),
 unit_id bigint NOT NULL REFERENCES core.business_unit,
 location_id bigint NOT NULL REFERENCES core.location,
 day date NOT NULL,
 domain text NOT NULL CHECK(domain IN ('reservation_completed','food_sale_line','maintenance_completed')),
 subject_key text NOT NULL,
 quantity integer NOT NULL CHECK(quantity>0),
 amount_qar numeric(18,2) NOT NULL CHECK(amount_qar>=0),
 cost_qar numeric(18,2) NOT NULL CHECK(cost_qar>=0),
 end_day date,
 batch_id bigint NOT NULL,
 row_no bigint NOT NULL,
 PRIMARY KEY(dataset_id,external_key),
 UNIQUE(batch_id,row_no),
 FOREIGN KEY(batch_id,row_no) REFERENCES engineering.raw_record(batch_id,row_no),
 CHECK((domain='reservation_completed' AND end_day IS NOT NULL AND end_day>day AND quantity=end_day-day AND cost_qar=0)
 OR (domain='food_sale_line' AND end_day IS NULL)
 OR (domain='maintenance_completed' AND end_day IS NULL AND quantity=1 AND amount_qar=0))
);
CREATE INDEX hospitality_observation_scope ON engineering.hospitality_observation(dataset_id,unit_id,location_id,domain,day);
CREATE TRIGGER hospitality_observation_location BEFORE INSERT ON engineering.hospitality_observation
 FOR EACH ROW EXECUTE FUNCTION engineering.guard_observation_location();
CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON engineering.hospitality_observation
 FOR EACH ROW EXECUTE FUNCTION governance.reject_mutation();
CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON engineering.hospitality_observation
 FOR EACH STATEMENT EXECUTE FUNCTION governance.reject_mutation();
CREATE VIEW analytics.ingested_hospitality_daily AS
 SELECT dataset_id,unit_id,location_id,day,domain,count(*) AS observations,
 sum(quantity) AS quantity,sum(amount_qar) AS amount_qar,sum(cost_qar) AS cost_qar
 FROM engineering.hospitality_observation GROUP BY 1,2,3,4,5;
CREATE VIEW analytics.ingested_food_monthly AS
 SELECT dataset_id,unit_id,location_id,date_trunc('month',day::timestamp)::date AS month,
 subject_key AS product_key,sum(quantity) AS sold_units,sum(amount_qar) AS revenue_qar,
 sum(cost_qar) AS cost_qar,sum(amount_qar-cost_qar) AS gross_profit_qar,
 sum(amount_qar-cost_qar)/NULLIF(sum(amount_qar),0) AS gross_margin_ratio
 FROM engineering.hospitality_observation WHERE domain='food_sale_line' GROUP BY 1,2,3,4,5;
CREATE VIEW analytics.ingested_maintenance_monthly AS
 SELECT dataset_id,unit_id,location_id,date_trunc('month',day::timestamp)::date AS month,
 subject_key AS asset_key,count(*) AS completed_jobs,sum(cost_qar) AS cost_qar
 FROM engineering.hospitality_observation WHERE domain='maintenance_completed' GROUP BY 1,2,3,4,5;
-- Reservation observations are grouped by arrival date, not recognized nightly revenue.
-- No API grants until dataset authorization is implemented.
