-- Source-scoped automotive observations, not authoritative operational postings.
CREATE TABLE engineering.automotive_observation (
 dataset_id bigint NOT NULL REFERENCES engineering.dataset,
 external_key text NOT NULL CHECK(length(external_key) BETWEEN 1 AND 128),
 unit_id bigint NOT NULL REFERENCES core.business_unit,
 location_id bigint NOT NULL REFERENCES core.location,
 day date NOT NULL,
 domain text NOT NULL CHECK(domain IN ('stock_movement','service_completed','warranty_claim','purchase_line')),
 subject_key text NOT NULL CHECK(length(subject_key) BETWEEN 1 AND 128),
 counterparty_key text,
 quantity integer NOT NULL,
 amount_qar numeric(18,2) NOT NULL CHECK(amount_qar>=0),
 batch_id bigint NOT NULL,
 row_no bigint NOT NULL,
 PRIMARY KEY(dataset_id,external_key),
 UNIQUE(batch_id,row_no),
 FOREIGN KEY(batch_id,row_no) REFERENCES engineering.raw_record(batch_id,row_no),
 CHECK((domain='stock_movement' AND quantity<>0 AND amount_qar=0 AND counterparty_key IS NULL)
 OR (domain IN ('service_completed','warranty_claim') AND quantity=1 AND counterparty_key IS NULL)
 OR (domain='purchase_line' AND quantity>0 AND counterparty_key IS NOT NULL))
);
CREATE INDEX automotive_observation_scope ON engineering.automotive_observation(dataset_id,unit_id,location_id,domain,day);
CREATE TRIGGER automotive_observation_location BEFORE INSERT ON engineering.automotive_observation
 FOR EACH ROW EXECUTE FUNCTION engineering.guard_observation_location();
CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON engineering.automotive_observation
 FOR EACH ROW EXECUTE FUNCTION governance.reject_mutation();
CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON engineering.automotive_observation
 FOR EACH STATEMENT EXECUTE FUNCTION governance.reject_mutation();
CREATE VIEW analytics.ingested_automotive_daily AS
 SELECT dataset_id,unit_id,location_id,day,domain,count(*) AS observations,
 sum(quantity) AS quantity,sum(amount_qar) AS amount_qar
 FROM engineering.automotive_observation GROUP BY 1,2,3,4,5;
CREATE VIEW analytics.ingested_stock_net_movement AS
 SELECT dataset_id,unit_id,location_id,subject_key AS part_key,sum(quantity) AS net_movement
 FROM engineering.automotive_observation WHERE domain='stock_movement' GROUP BY 1,2,3,4;
CREATE VIEW analytics.ingested_supplier_purchases AS
 SELECT dataset_id,unit_id,location_id,counterparty_key AS supplier_key,
 date_trunc('month',day::timestamp)::date AS month,sum(quantity) AS ordered_units,sum(amount_qar) AS ordered_value_qar
 FROM engineering.automotive_observation WHERE domain='purchase_line' GROUP BY 1,2,3,4,5;
-- Net movement is not stock on hand; opening balances and source completeness are unverified.
-- No grants pending dataset authorization.
