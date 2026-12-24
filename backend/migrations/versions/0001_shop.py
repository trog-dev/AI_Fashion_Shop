"""Initial FashionShop database, independent of UniPortal."""
from alembic import op
import sqlalchemy as sa
revision="0001_shop"
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("users",sa.Column("id",sa.Integer,primary_key=True),sa.Column("email",sa.String(255),nullable=False,unique=True),sa.Column("full_name",sa.String(150),nullable=False),sa.Column("password_hash",sa.String(255),nullable=False),sa.Column("role",sa.String(20),nullable=False),sa.Column("is_active",sa.Boolean,nullable=False),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.CheckConstraint("role IN ('admin','staff','customer')",name="ck_users_role"))
    op.create_table("categories",sa.Column("id",sa.Integer,primary_key=True),sa.Column("name",sa.String(80),nullable=False,unique=True))
    op.create_table("products",sa.Column("id",sa.Integer,primary_key=True),sa.Column("category_id",sa.Integer,sa.ForeignKey("categories.id"),nullable=False),sa.Column("name",sa.String(180),nullable=False),sa.Column("description",sa.Text,nullable=False),sa.Column("price",sa.Integer,nullable=False),sa.Column("image",sa.String(250),nullable=False),sa.Column("active",sa.Boolean,nullable=False),sa.CheckConstraint("price > 0"))
    op.create_table("variants",sa.Column("id",sa.Integer,primary_key=True),sa.Column("product_id",sa.Integer,sa.ForeignKey("products.id"),nullable=False),sa.Column("size",sa.String(20),nullable=False),sa.Column("color",sa.String(60),nullable=False),sa.Column("stock",sa.Integer,nullable=False),sa.UniqueConstraint("product_id","size","color"),sa.CheckConstraint("stock >= 0"))
    op.create_index("ix_variants_product_id","variants",["product_id"])
    op.create_table("orders",sa.Column("id",sa.Integer,primary_key=True),sa.Column("user_id",sa.Integer,sa.ForeignKey("users.id"),nullable=False),sa.Column("recipient",sa.String(150),nullable=False),sa.Column("phone",sa.String(30),nullable=False),sa.Column("address",sa.Text,nullable=False),sa.Column("status",sa.String(30),nullable=False),sa.Column("total",sa.Integer,nullable=False),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))
    op.create_index("ix_orders_user_id","orders",["user_id"])
    op.create_table("order_items",sa.Column("id",sa.Integer,primary_key=True),sa.Column("order_id",sa.Integer,sa.ForeignKey("orders.id"),nullable=False),sa.Column("variant_id",sa.Integer,sa.ForeignKey("variants.id"),nullable=False),sa.Column("title",sa.String(260),nullable=False),sa.Column("quantity",sa.Integer,nullable=False),sa.Column("unit_price",sa.Integer,nullable=False))
    op.create_index("ix_order_items_order_id","order_items",["order_id"])
def downgrade():
    for name in ["order_items","orders","variants","products","categories","users"]:op.drop_table(name)
