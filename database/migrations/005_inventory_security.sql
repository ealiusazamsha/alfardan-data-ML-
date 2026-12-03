-- 005: inventory ledger and scoped read access; local PostgreSQL, no paid dependencies.
-- Lock the ledger while backfilling. Negative historical balances fail the migration.
LOCK TABLE automotive.part_movement IN SHARE ROW EXCLUSIVE MODE;
CREATE TABLE automotive.part_balance (
 part_id bigint REFERENCES automotive.part,
 location_id bigint REFERENCES core.location,
 on_hand bigint NOT NULL DEFAULT 0 CHECK(on_hand>=0),
 PRIMARY KEY(part_id,location_id)
);
INSERT INTO automotive.part_balance(part_id,location_id,on_hand)
SELECT part_id,location_id,sum(quantity_delta) FROM automotive.part_movement GROUP BY 1,2;
CREATE FUNCTION automotive.apply_part_movement() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 INSERT INTO automotive.part_balance(part_id,location_id) VALUES(NEW.part_id,NEW.location_id)
 ON CONFLICT(part_id,location_id) DO NOTHING;
 UPDATE automotive.part_balance SET on_hand=on_hand+NEW.quantity_delta
 WHERE part_id=NEW.part_id AND location_id=NEW.location_id;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION automotive.apply_part_movement() FROM PUBLIC;
CREATE TRIGGER apply_part_movement AFTER INSERT ON automotive.part_movement
FOR EACH ROW EXECUTE FUNCTION automotive.apply_part_movement();
CREATE FUNCTION governance.reject_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 RAISE EXCEPTION 'Append-only relation: %',TG_TABLE_NAME USING ERRCODE='23514';
END $$;
CREATE TRIGGER append_only_movement BEFORE UPDATE OR DELETE ON automotive.part_movement
FOR EACH ROW EXECUTE FUNCTION governance.reject_mutation();
CREATE TRIGGER append_only_movement_truncate BEFORE TRUNCATE ON automotive.part_movement
FOR EACH STATEMENT EXECUTE FUNCTION governance.reject_mutation();
CREATE TRIGGER append_only_audit BEFORE UPDATE OR DELETE ON governance.audit_event
FOR EACH ROW EXECUTE FUNCTION governance.reject_mutation();
CREATE TRIGGER append_only_audit_truncate BEFORE TRUNCATE ON governance.audit_event
FOR EACH STATEMENT EXECUTE FUNCTION governance.reject_mutation();

-- Read-only role. Provision each login separately; principal.subject must equal
-- its actual PostgreSQL login. No caller-controlled session variable is trusted.
DO $$ BEGIN
 IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='alfardan_scoped_reader') THEN
  CREATE ROLE alfardan_scoped_reader NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
 ELSIF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='alfardan_scoped_reader'
 AND (rolcanlogin OR rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)) THEN
  RAISE EXCEPTION 'Unsafe existing alfardan_scoped_reader role';
 END IF;
END $$;
CREATE FUNCTION governance.can_read_unit(target_unit bigint) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
 SELECT EXISTS (
 SELECT 1 FROM governance.principal p
 JOIN governance.assignment a ON a.principal_id=p.id
 JOIN governance.role_permission rp ON rp.role_id=a.role_id
 JOIN governance.permission perm ON perm.id=rp.permission_id
 WHERE p.enabled AND p.subject=session_user::text AND a.unit_id=target_unit
 AND perm.resource='unit_data' AND perm.action='read')
$$;
REVOKE ALL ON FUNCTION governance.can_read_unit(bigint) FROM PUBLIC;
GRANT USAGE ON SCHEMA core,automotive,knowledge,governance TO alfardan_scoped_reader;
GRANT EXECUTE ON FUNCTION governance.can_read_unit(bigint) TO alfardan_scoped_reader;
ALTER TABLE core.business_unit ENABLE ROW LEVEL SECURITY;
CREATE POLICY scoped_read ON core.business_unit FOR SELECT TO alfardan_scoped_reader USING(governance.can_read_unit(id));
ALTER TABLE core.location ENABLE ROW LEVEL SECURITY;
CREATE POLICY scoped_read ON core.location FOR SELECT TO alfardan_scoped_reader USING(governance.can_read_unit(unit_id));
ALTER TABLE automotive.lead ENABLE ROW LEVEL SECURITY;
CREATE POLICY scoped_read ON automotive.lead FOR SELECT TO alfardan_scoped_reader USING(EXISTS(SELECT 1 FROM core.location l WHERE l.id=location_id));
ALTER TABLE automotive.sale_order ENABLE ROW LEVEL SECURITY;
CREATE POLICY scoped_read ON automotive.sale_order FOR SELECT TO alfardan_scoped_reader USING(EXISTS(SELECT 1 FROM core.location l WHERE l.id=location_id));
ALTER TABLE automotive.sale_line ENABLE ROW LEVEL SECURITY;
CREATE POLICY scoped_read ON automotive.sale_line FOR SELECT TO alfardan_scoped_reader USING(EXISTS(SELECT 1 FROM automotive.sale_order o WHERE o.id=order_id));
ALTER TABLE automotive.part_movement ENABLE ROW LEVEL SECURITY;
CREATE POLICY scoped_read ON automotive.part_movement FOR SELECT TO alfardan_scoped_reader USING(EXISTS(SELECT 1 FROM core.location l WHERE l.id=location_id));
ALTER TABLE automotive.part_balance ENABLE ROW LEVEL SECURITY;
CREATE POLICY scoped_read ON automotive.part_balance FOR SELECT TO alfardan_scoped_reader USING(EXISTS(SELECT 1 FROM core.location l WHERE l.id=location_id));
ALTER TABLE knowledge.document ENABLE ROW LEVEL SECURITY;
CREATE POLICY scoped_read ON knowledge.document FOR SELECT TO alfardan_scoped_reader USING(review_status='approved' AND governance.can_read_unit(unit_id));
ALTER TABLE knowledge.chunk ENABLE ROW LEVEL SECURITY;
CREATE POLICY scoped_read ON knowledge.chunk FOR SELECT TO alfardan_scoped_reader USING(EXISTS(SELECT 1 FROM knowledge.document d WHERE d.id=document_id));
GRANT SELECT ON core.business_unit,core.location,automotive.lead,automotive.sale_order,automotive.sale_line,
 automotive.part_movement,automotive.part_balance,knowledge.document,knowledge.chunk TO alfardan_scoped_reader;
-- No grants on owner-executed analytics views, shared customer records, or other domains.
