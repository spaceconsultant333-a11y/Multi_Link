from app.models.entities import AuditLog
def audit(db, admin_id, action, entity_type, entity_id=None):
    db.add(AuditLog(admin_id=admin_id, action=action, entity_type=entity_type,
                    entity_id=str(entity_id) if entity_id is not None else None))
