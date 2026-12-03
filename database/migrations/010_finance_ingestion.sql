-- Source-scoped reconciled journals, intentionally not posted into the authoritative GL.
CREATE TABLE engineering.imported_journal (
 dataset_id bigint NOT NULL REFERENCES engineering.dataset,
 journal_key text NOT NULL,
 unit_id bigint NOT NULL REFERENCES core.business_unit,
 posted_on date NOT NULL,
 batch_id bigint NOT NULL REFERENCES engineering.ingestion_batch,
 PRIMARY KEY(dataset_id,journal_key),
 UNIQUE(dataset_id,journal_key,batch_id)
);
CREATE TABLE engineering.imported_journal_line (
 dataset_id bigint NOT NULL,
 journal_key text NOT NULL,
 line_key text NOT NULL,
 account_id bigint NOT NULL REFERENCES finance.account,
 debit numeric(18,2) NOT NULL,
 credit numeric(18,2) NOT NULL,
 batch_id bigint NOT NULL,
 row_no bigint NOT NULL,
 PRIMARY KEY(dataset_id,journal_key,line_key),
 UNIQUE(batch_id,row_no),
 FOREIGN KEY(dataset_id,journal_key,batch_id) REFERENCES engineering.imported_journal(dataset_id,journal_key,batch_id),
 FOREIGN KEY(batch_id,row_no) REFERENCES engineering.raw_record(batch_id,row_no),
 CHECK((debit>0 AND credit=0) OR (credit>0 AND debit=0))
);
CREATE FUNCTION engineering.check_imported_journal() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE n bigint; balance numeric;
BEGIN
 SELECT count(*),coalesce(sum(debit-credit),0) INTO n,balance
 FROM engineering.imported_journal_line WHERE dataset_id=NEW.dataset_id AND journal_key=NEW.journal_key;
 IF n<2 OR balance<>0 THEN RAISE EXCEPTION 'Imported journal not balanced' USING ERRCODE='23514'; END IF;
 RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER imported_journal_balanced AFTER INSERT ON engineering.imported_journal
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION engineering.check_imported_journal();
CREATE CONSTRAINT TRIGGER imported_line_balanced AFTER INSERT ON engineering.imported_journal_line
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION engineering.check_imported_journal();
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['imported_journal','imported_journal_line'] LOOP
 EXECUTE format('CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON engineering.%I FOR EACH ROW EXECUTE FUNCTION governance.reject_mutation()',t);
 EXECUTE format('CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON engineering.%I FOR EACH STATEMENT EXECUTE FUNCTION governance.reject_mutation()',t);
 END LOOP;
END $$;
CREATE VIEW analytics.ingested_trial_balance AS
 SELECT j.dataset_id,j.unit_id,date_trunc('month',j.posted_on::timestamp)::date AS month,l.account_id,
 sum(l.debit) AS debit_qar,sum(l.credit) AS credit_qar,sum(l.debit-l.credit) AS net_debit_qar
 FROM engineering.imported_journal j JOIN engineering.imported_journal_line l USING(dataset_id,journal_key)
 GROUP BY 1,2,3,4;
