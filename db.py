INDEXES: dict[str, list[IndexModel]] = {
    "status_checks": [IndexModel([("timestamp", DESCENDING)], name="timestamp_desc")],
    "users": [
        IndexModel([("email", ASCENDING)], name="email_unique", unique=True),
    ],
    "sessions": [
        IndexModel([("id", ASCENDING)], name="id_unique", unique=True),
        IndexModel([("expires_at", ASCENDING)], name="expires_at_ttl", expireAfterSeconds=0),
    ],
    "interviews": [
        IndexModel([("interviewer_id", ASCENDING), ("created_at", DESCENDING)], name="interviewer_created"),
        IndexModel([("candidate_email", ASCENDING), ("scheduled_at", ASCENDING)], name="candidate_scheduled"),
    ],
    "activities": [
        IndexModel([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="owner_created"),
        IndexModel([("student_email", ASCENDING), ("created_at", DESCENDING)], name="student_created"),
    ],
}
