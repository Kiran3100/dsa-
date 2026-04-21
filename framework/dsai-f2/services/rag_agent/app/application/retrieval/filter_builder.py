from qdrant_client.models import Filter, FieldCondition, MatchValue

class QdrantFilterBuilder:

    def build_qdrant_filter(tenant_id: str, user_id: str | None, conversation_type: str):
        must_conditions = [
            FieldCondition(
                key="tenant_id",
                match=MatchValue(value=tenant_id)
            )
        ]

        # Add user filter ONLY for private
        if conversation_type == "private":
            must_conditions.append(
                FieldCondition(
                    key="user_id",
                    match=MatchValue(value=user_id)
                )
            )

        return Filter(
            must=must_conditions
        )
