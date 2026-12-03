-- 007: serialize journal edits using a new parent row version, and protect
-- posted history against TRUNCATE. Administrative DDL remains trusted.
CREATE OR REPLACE FUNCTION finance.guard_line() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE parent_id bigint; state text;
BEGIN
 IF TG_OP='UPDATE' AND NEW.journal_id<>OLD.journal_id THEN
  RAISE EXCEPTION 'Journal line cannot move between journals' USING ERRCODE='23514';
 END IF;
 IF TG_OP='DELETE' THEN parent_id:=OLD.journal_id; ELSE parent_id:=NEW.journal_id; END IF;
 UPDATE finance.journal SET status=status WHERE id=parent_id AND status='draft'
 RETURNING status INTO state;
 IF NOT FOUND THEN
  RAISE EXCEPTION 'Journal lines require a draft journal' USING ERRCODE='23514';
 END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER protect_journal_truncate BEFORE TRUNCATE ON finance.journal
FOR EACH STATEMENT EXECUTE FUNCTION governance.reject_mutation();
CREATE TRIGGER protect_journal_line_truncate BEFORE TRUNCATE ON finance.journal_line
FOR EACH STATEMENT EXECUTE FUNCTION governance.reject_mutation();
-- Same dataset version cannot be designated as multiple splits for one model.
ALTER TABLE ml.training_dataset ADD CONSTRAINT unique_model_dataset_split UNIQUE(model_version_id,dataset_version_id);
-- Separate read-only analytics views run with the caller's permissions.
CREATE VIEW analytics.scoped_sales_monthly WITH (security_invoker=true) AS
 SELECT l.unit_id,date_trunc('month',o.ordered_on::timestamp)::date AS month,
 count(DISTINCT o.id) AS orders,sum(s.net_amount) AS revenue_qar,
 sum(s.net_amount-s.cost) AS gross_margin_qar
 FROM automotive.sale_order o JOIN automotive.sale_line s ON s.order_id=o.id
 JOIN core.location l ON l.id=o.location_id WHERE o.status='completed' GROUP BY 1,2;
CREATE VIEW analytics.scoped_part_stock WITH (security_invoker=true) AS
 SELECT part_id,location_id,on_hand FROM automotive.part_balance;
CREATE VIEW analytics.scoped_occupancy_daily WITH (security_invoker=true) AS
 SELECT t.property_id,n.day,count(*) FILTER(WHERE n.available) AS available_nights,
 count(*) FILTER(WHERE n.occupied) AS occupied_nights,sum(n.revenue) AS room_revenue_qar
 FROM hospitality.room_night n JOIN hospitality.room r ON r.id=n.room_id
 JOIN hospitality.room_type t ON t.id=r.type_id GROUP BY 1,2;
GRANT USAGE ON SCHEMA analytics TO alfardan_scoped_reader;
GRANT SELECT ON analytics.scoped_sales_monthly,analytics.scoped_part_stock,
 analytics.scoped_occupancy_daily TO alfardan_scoped_reader;
-- Authenticated database logins may append their own explicitly submitted audit
-- events via a narrow API. This does not attest that the claimed outcome is true.
CREATE FUNCTION governance.record_reader_event(event_action text,event_resource text,event_outcome text)
RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE actor bigint; event_id bigint;
BEGIN
 SELECT id INTO actor FROM governance.principal WHERE subject=session_user::text AND enabled;
 IF actor IS NULL THEN RAISE EXCEPTION 'Unknown or disabled principal' USING ERRCODE='42501'; END IF;
 IF event_action IS NULL OR length(trim(event_action)) NOT BETWEEN 1 AND 128
 OR event_resource IS NULL OR length(trim(event_resource)) NOT BETWEEN 1 AND 512
 OR event_outcome IS NULL OR length(trim(event_outcome)) NOT BETWEEN 1 AND 128 THEN
 RAISE EXCEPTION 'Invalid audit event fields' USING ERRCODE='23514';
 END IF;
 INSERT INTO governance.audit_event(principal_id,action,resource,outcome)
 VALUES(actor,event_action,event_resource,event_outcome) RETURNING id INTO event_id;
 RETURN event_id;
END $$;
REVOKE ALL ON FUNCTION governance.record_reader_event(text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION governance.record_reader_event(text,text,text) TO alfardan_scoped_reader;
