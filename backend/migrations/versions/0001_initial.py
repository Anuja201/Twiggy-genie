"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-22
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def _ts():
    return [sa.Column("created_at", TZ, nullable=False), sa.Column("updated_at", TZ, nullable=False)]


def upgrade() -> None:
    op.create_table("users",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("is_eval", sa.Boolean, nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False), *_ts())
    op.create_table("user_profiles",
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False), sa.Column("city", sa.String(40), nullable=False),
        sa.Column("diet", sa.String(12), nullable=False), sa.Column("allergens", sa.JSON, nullable=False),
        sa.Column("default_budget", sa.Numeric(10, 2)), *_ts(),
        sa.CheckConstraint("diet IN ('veg','nonveg','jain','eggetarian')", name="ck_profile_diet"))
    op.create_table("addresses",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(60), nullable=False), sa.Column("line1", sa.String(255), nullable=False),
        sa.Column("city", sa.String(40), nullable=False), sa.Column("lat", sa.Float), sa.Column("lng", sa.Float),
        sa.Column("is_default", sa.Boolean, nullable=False), *_ts())
    op.create_index("ix_addresses_user_id", "addresses", ["user_id"])
    op.create_table("auth_tokens",
        sa.Column("jti", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(12), nullable=False), sa.Column("expires_at", TZ, nullable=False),
        sa.Column("revoked_at", TZ), sa.Column("created_at", TZ, nullable=False))
    op.create_index("ix_auth_tokens_user_id", "auth_tokens", ["user_id"])

    op.create_table("restaurants",
        sa.Column("id", sa.String(8), primary_key=True), sa.Column("name", sa.String(120), nullable=False),
        sa.Column("city", sa.String(40), nullable=False), sa.Column("cuisine", sa.String(40), nullable=False),
        sa.Column("description", sa.Text), sa.Column("description_flagged", sa.Boolean, nullable=False),
        sa.Column("lat", sa.Float), sa.Column("lng", sa.Float), sa.Column("rating", sa.Numeric(2, 1)),
        sa.Column("open_hours", sa.String(16)), sa.Column("is_open", sa.Boolean, nullable=False),
        sa.Column("price_band", sa.Integer), *_ts(),
        sa.CheckConstraint("price_band IS NULL OR price_band BETWEEN 1 AND 4", name="ck_rest_band"))
    op.create_index("ix_restaurants_city_open", "restaurants", ["city", "is_open"])
    op.create_index("ix_restaurants_cuisine", "restaurants", ["cuisine"])
    op.create_table("dishes",
        sa.Column("id", sa.String(8), primary_key=True),
        sa.Column("restaurant_id", sa.String(8), sa.ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(160), nullable=False), sa.Column("veg_type", sa.String(8)),
        sa.Column("jain_friendly", sa.Boolean), sa.Column("spice_level", sa.Integer), sa.Column("allergens", sa.JSON),
        sa.Column("price", sa.Numeric(10, 2), nullable=False), sa.Column("prep_minutes", sa.Integer),
        sa.Column("rating", sa.Numeric(2, 1)), sa.Column("is_available", sa.Boolean, nullable=False), *_ts(),
        sa.CheckConstraint("veg_type IS NULL OR veg_type IN ('veg','egg','nonveg')", name="ck_dish_vegtype"),
        sa.CheckConstraint("spice_level IS NULL OR spice_level BETWEEN 0 AND 5", name="ck_dish_spice"),
        sa.CheckConstraint("price >= 0", name="ck_dish_price"))
    op.create_index("ix_dishes_restaurant_id", "dishes", ["restaurant_id"])
    op.create_index("ix_dishes_veg_jain", "dishes", ["veg_type", "jain_friendly"])
    op.create_index("ix_dishes_price", "dishes", ["price"])

    op.create_table("carts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(12), nullable=False), sa.Column("version", sa.Integer, nullable=False), *_ts())
    op.create_index("ix_carts_user_id", "carts", ["user_id"])
    op.create_index("uq_carts_one_active", "carts", ["user_id"], unique=True,
                    postgresql_where=sa.text("status = 'ACTIVE'"), sqlite_where=sa.text("status = 'ACTIVE'"))
    op.create_table("cart_items",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("cart_id", sa.String(36), sa.ForeignKey("carts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("dish_id", sa.String(8), sa.ForeignKey("dishes.id"), nullable=False),
        sa.Column("quantity", sa.Integer, nullable=False), *_ts(),
        sa.UniqueConstraint("cart_id", "dish_id", name="uq_cart_dish"),
        sa.CheckConstraint("quantity > 0", name="ck_cartitem_qty"))
    op.create_index("ix_cart_items_cart_id", "cart_items", ["cart_id"])

    op.create_table("order_confirmations",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("confirmation_id", sa.String(64), nullable=False, unique=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("cart_id", sa.String(36), sa.ForeignKey("carts.id"), nullable=False),
        sa.Column("cart_version", sa.Integer, nullable=False), sa.Column("cart_snapshot", sa.JSON, nullable=False),
        sa.Column("total_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("requires_high_value_ack", sa.Boolean, nullable=False), sa.Column("status", sa.String(12), nullable=False),
        sa.Column("created_at", TZ, nullable=False), sa.Column("expires_at", TZ, nullable=False), sa.Column("consumed_at", TZ),
        sa.CheckConstraint("status IN ('PENDING','CONSUMED','INVALIDATED')", name="ck_conf_status"))
    op.create_index("ix_order_confirmations_user_id", "order_confirmations", ["user_id"])
    op.create_table("orders",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("restaurant_id", sa.String(8), sa.ForeignKey("restaurants.id"), nullable=False),
        sa.Column("confirmation_id", sa.String(36), sa.ForeignKey("order_confirmations.id"), nullable=False, unique=True),
        sa.Column("status", sa.String(20), nullable=False), sa.Column("subtotal", sa.Numeric(10, 2), nullable=False),
        sa.Column("charges", sa.JSON, nullable=False), sa.Column("total", sa.Numeric(10, 2), nullable=False),
        sa.Column("delivery_address", sa.JSON, nullable=False), sa.Column("eta_minutes", sa.Integer, nullable=False),
        sa.Column("placed_at", TZ, nullable=False), sa.Column("status_changed_at", TZ, nullable=False), *_ts(),
        sa.CheckConstraint("status IN ('PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED','CANCELLED')", name="ck_order_status"))
    op.create_index("ix_orders_user_id", "orders", ["user_id"])
    op.create_index("ix_orders_status", "orders", ["status"])
    op.create_table("order_items",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.String(36), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("dish_id", sa.String(8), sa.ForeignKey("dishes.id"), nullable=False),
        sa.Column("name", sa.String(160), nullable=False), sa.Column("unit_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("quantity", sa.Integer, nullable=False), sa.Column("veg_type", sa.String(8)), sa.Column("allergens", sa.JSON))
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"])
    op.create_table("order_status_history",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.String(36), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("from_status", sa.String(20)), sa.Column("to_status", sa.String(20), nullable=False),
        sa.Column("changed_at", TZ, nullable=False), sa.Column("source", sa.String(20), nullable=False))
    op.create_index("ix_order_status_history_order_id", "order_status_history", ["order_id"])

    op.create_table("conversations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False), *_ts())
    op.create_index("ix_conversations_user_id", "conversations", ["user_id"])
    op.create_table("conversation_messages",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("conversation_id", sa.String(36), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(12), nullable=False), sa.Column("content", sa.Text, nullable=False),
        sa.Column("tool_calls", sa.JSON), sa.Column("created_at", TZ, nullable=False))
    op.create_index("ix_conversation_messages_conversation_id", "conversation_messages", ["conversation_id"])


def downgrade() -> None:
    for table in ("conversation_messages", "conversations", "order_status_history", "order_items", "orders",
                  "order_confirmations", "cart_items", "carts", "dishes", "restaurants", "auth_tokens",
                  "addresses", "user_profiles", "users"):
        op.drop_table(table)
