# Draft screen coverage
This maps the supplied reconciliation registry to candidate data sources; it is not a claim that the screens or all metrics are implemented.

| Screen | Candidate tables / views |
|---|---|
| S01–S04 | reporting.kpi_definition, reporting.kpi_observation, reporting.conversation, reporting.message |
| S05–S06 | automotive.lead, sale_order, sale_line, delivery, analytics.auto_sales_monthly, analytics.auto_lead_cohort |
| S07 | automotive.service_order, service_line, customer_feedback |
| S08 | automotive.part, part_movement, purchase_order, purchase_line, supplier, analytics.part_stock |
| S09 | automotive.warranty, warranty_claim, ml.prediction |
| S10 | core.customer, automotive.lead, sale_order, service_order, customer_feedback |
| S11–S12 | hospitality.property, room, reservation, room_night, analytics.occupancy_daily |
| S13 | hospitality.outlet, food_order, food_line |
| S14 | hospitality.asset, asset_reading, maintenance_order, ml.prediction |
| S15 | finance.journal, journal_line, budget, analytics.occupancy_daily |
| S16–S17 | risk.event, impact |
| S18, S20 | ml.prediction, model_version |
| S19 | risk.mitigation, impact |
| S21–S22 | risk.scenario, simulation, sensitivity |
| S23–S26 | engineering.pipeline_run, lineage_edge, quality_result, quarantine, dataset, source |
| S27 | engineering.infrastructure_metric |
| S28–S31 | ml.model, model_version, monitoring_result, feature_definition, feature_value, attribution |
| S32–S35 | governance.principal, role, permission, role_permission, assignment, audit_event, access_request, configuration |
| S36 | engineering.source, ingestion_batch, knowledge.document, chunk |
| S37–S40 | reporting.conversation, message, report, report_schedule, report_run |
