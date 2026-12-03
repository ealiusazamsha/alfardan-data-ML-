import os
import psycopg
import pytest
from database.migrate import migrate
EXPECTED=["core.business_unit","core.location","core.customer","core.product","core.calendar","core.exchange_rate","automotive.vehicle_model","automotive.vehicle","automotive.lead","automotive.lead_event","automotive.sale_order","automotive.sale_line","automotive.delivery","automotive.service_order","automotive.service_line","automotive.part","automotive.part_movement","automotive.part_balance","automotive.supplier","automotive.purchase_order","automotive.purchase_line","automotive.warranty","automotive.warranty_claim","automotive.customer_feedback","hospitality.property","hospitality.room_type","hospitality.room","hospitality.reservation","hospitality.room_night","hospitality.outlet","hospitality.food_order","hospitality.food_line","hospitality.asset","hospitality.asset_reading","hospitality.maintenance_order","finance.account","finance.journal","finance.journal_line","finance.budget","risk.event","risk.impact","risk.mitigation","risk.scenario","risk.simulation","risk.sensitivity","governance.principal","governance.role","governance.permission","governance.role_permission","governance.assignment","governance.audit_event","governance.access_request","governance.configuration","engineering.imported_journal","engineering.imported_journal_line","engineering.automotive_observation","engineering.hospitality_observation","engineering.external_signal","engineering.document_origin","engineering.ingestion_job","engineering.ingestion_attempt","engineering.public_snapshot","engineering.public_observation","engineering.raw_object","engineering.operational_observation","engineering.revenue_observation","engineering.source","engineering.dataset","engineering.dataset_version","engineering.ingestion_batch","engineering.raw_record","engineering.pipeline_run","engineering.quality_result","engineering.quarantine","engineering.lineage_edge","engineering.infrastructure_metric","ml.model","ml.model_version","ml.training_dataset","ml.feature_definition","ml.feature_value","ml.prediction","ml.monitoring_result","ml.attribution","knowledge.web_job","knowledge.web_job_attempt","knowledge.web_review","knowledge.web_snapshot","knowledge.web_passage","knowledge.document","knowledge.chunk","knowledge.embedding_model","knowledge.embedding","reporting.kpi_definition","reporting.kpi_observation","reporting.conversation","reporting.message","reporting.report","reporting.report_schedule","reporting.report_run"]
def test_schema():
    migrate()
    migrate()
    with psycopg.connect(os.environ["DATABASE_URL"]) as c:
        rows=c.execute("SELECT schemaname||'.'||tablename FROM pg_tables").fetchall()
        assert set(EXPECTED)<=set(x[0] for x in rows)
        assert c.execute("SELECT count(*) FROM schema_admin.migration").fetchone()[0]==18
        assert c.execute("SELECT count(*) FROM analytics.auto_sales_monthly").fetchone()[0]>=0
        assert c.execute("SELECT count(*) FROM analytics.occupancy_daily").fetchone()[0]>=0
def test_constraints():
    with psycopg.connect(os.environ["DATABASE_URL"]) as c:
        with pytest.raises(psycopg.errors.CheckViolation):
            with c.transaction():
                c.execute("INSERT INTO core.exchange_rate VALUES ('2026-01-01','QAR',-1)")
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            with c.transaction():
                c.execute("INSERT INTO automotive.vehicle_model(product_id,brand,model) VALUES (-1,'test','test')")
