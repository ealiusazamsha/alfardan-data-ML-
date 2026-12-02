-- Additive hardening; original migrations remain immutable.
ALTER TABLE automotive.lead ADD CONSTRAINT lead_identity UNIQUE(id,customer_id,location_id);
ALTER TABLE automotive.sale_order ADD CONSTRAINT order_lead_identity FOREIGN KEY(lead_id,customer_id,location_id) REFERENCES automotive.lead(id,customer_id,location_id);
ALTER TABLE automotive.service_order ADD CONSTRAINT service_customer UNIQUE(id,customer_id);
ALTER TABLE automotive.customer_feedback ADD CONSTRAINT feedback_service_customer FOREIGN KEY(service_id,customer_id) REFERENCES automotive.service_order(id,customer_id);
ALTER TABLE automotive.service_order ADD CONSTRAINT service_closed_time CHECK(status <> 'closed' OR closed_at IS NOT NULL);
ALTER TABLE hospitality.reservation ADD CONSTRAINT reservation_room UNIQUE(id,room_id);
ALTER TABLE hospitality.room_night ADD CONSTRAINT night_reservation_room FOREIGN KEY(reservation_id,room_id) REFERENCES hospitality.reservation(id,room_id);
CREATE EXTENSION IF NOT EXISTS btree_gist;
-- Proposed booking lifecycle; cancelled/no-show bookings release capacity.
ALTER TABLE hospitality.reservation ADD CONSTRAINT reservation_status CHECK(status IN ('pending','confirmed','checked_in','checked_out','cancelled','no_show'));
ALTER TABLE hospitality.reservation ADD CONSTRAINT no_room_overlap EXCLUDE USING gist (room_id WITH =, daterange(arrival,departure,'[)') WITH &&) WHERE (status IN ('confirmed','checked_in','checked_out'));
ALTER TABLE governance.access_request ADD CONSTRAINT reviewed_decision CHECK(status='pending' OR reviewer_id IS NOT NULL);
ALTER TABLE engineering.quarantine ADD CONSTRAINT positive_row CHECK(row_no>0);
ALTER TABLE knowledge.document ADD CONSTRAINT document_sha256 CHECK(content_sha256 ~ '^[0-9a-f]{64}$');
ALTER TABLE reporting.report_schedule ADD CONSTRAINT schedule_report UNIQUE(id,report_id);
ALTER TABLE reporting.report_run ADD CONSTRAINT run_schedule_report FOREIGN KEY(schedule_id,report_id) REFERENCES reporting.report_schedule(id,report_id);

-- Serialize edits to a journal through its parent row. Posted journals are immutable.
CREATE FUNCTION finance.guard_journal() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE n bigint; balance numeric;
BEGIN
 IF TG_OP='DELETE' THEN
   IF OLD.status='posted' THEN RAISE EXCEPTION 'Posted journal is immutable' USING ERRCODE='23514'; END IF;
   RETURN OLD;
 END IF;
 IF TG_OP='UPDATE' AND OLD.status='posted' THEN
   RAISE EXCEPTION 'Posted journal is immutable' USING ERRCODE='23514';
 END IF;
 IF NEW.status='posted' THEN
   SELECT count(*),coalesce(sum(debit-credit),0) INTO n,balance FROM finance.journal_line WHERE journal_id=NEW.id;
   IF n<2 OR balance<>0 THEN RAISE EXCEPTION 'Journal must contain at least two balanced lines' USING ERRCODE='23514'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER guard_journal BEFORE INSERT OR UPDATE OR DELETE ON finance.journal FOR EACH ROW EXECUTE FUNCTION finance.guard_journal();
CREATE FUNCTION finance.guard_line() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE parent_id bigint; state text;
BEGIN
 IF TG_OP='UPDATE' AND NEW.journal_id<>OLD.journal_id THEN
   RAISE EXCEPTION 'Journal line cannot move between journals' USING ERRCODE='23514';
 END IF;
 IF TG_OP='DELETE' THEN parent_id:=OLD.journal_id; ELSE parent_id:=NEW.journal_id; END IF;
 SELECT status INTO state FROM finance.journal WHERE id=parent_id FOR UPDATE;
 IF state='posted' THEN RAISE EXCEPTION 'Posted journal lines are immutable' USING ERRCODE='23514'; END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER guard_line BEFORE INSERT OR UPDATE OR DELETE ON finance.journal_line FOR EACH ROW EXECUTE FUNCTION finance.guard_line();
