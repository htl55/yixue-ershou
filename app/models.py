"""SQLAlchemy ORM 模型：用户、分类、商品、订单、留言、求购、信用记录（8 张表）。"""
from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False)
    nickname = db.Column(db.String(32), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(16), nullable=False, default="buyer")  # buyer / seller / admin
    credit_score = db.Column(db.Integer, nullable=False, default=100)
    deals = db.Column(db.Integer, nullable=False, default=0)  # 完成交易笔数
    bio = db.Column(db.String(120), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    products = db.relationship("Product", back_populates="seller", lazy="dynamic")
    want_posts = db.relationship("WantPost", back_populates="user", lazy="dynamic")

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password, method="pbkdf2:sha256", salt_length=16)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_buyer(self) -> bool:
        return self.role == "buyer"

    @property
    def is_seller(self) -> bool:
        return self.role == "seller"

    @property
    def role_name(self) -> str:
        return {"buyer": "买家", "seller": "卖家", "admin": "管理员"}.get(self.role, self.role)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User {self.username} role={self.role} credit={self.credit_score}>"


@login_manager.user_loader
def load_user(user_id: str):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(32), unique=True, nullable=False)
    sort = db.Column(db.Integer, nullable=False, default=0)

    # 集合型关系不能对 scalars() 结果直接 .all()（joined 需 unique()）；改用按需动态加载
    products = db.relationship("Product", back_populates="category")


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    title = db.Column(db.String(80), nullable=False)
    subtitle = db.Column(db.String(120), nullable=False, default="")
    description = db.Column(db.Text, nullable=False, default="")
    price = db.Column(db.Numeric(8, 2), nullable=False)
    original_price = db.Column(db.Numeric(8, 2), nullable=False)
    quality = db.Column(db.String(20), nullable=False, default="九成新")  # 成色
    image = db.Column(db.String(120), nullable=False, default="default.svg")
    status = db.Column(db.String(16), nullable=False, default="待审核", index=True)
    # 待审核 / 在售 / 已下架 / 已售出 / 已驳回
    reject_reason = db.Column(db.String(120), nullable=False, default="")
    views = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    seller = db.relationship("User", back_populates="products", lazy="joined")
    category = db.relationship("Category", back_populates="products", lazy="joined")

    @property
    def discount_percent(self) -> int:
        try:
            if self.original_price and self.original_price > 0:
                return int(round(float(self.price) / float(self.original_price) * 100))
        except Exception:  # pragma: no cover
            pass
        return 100

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Product {self.id} {self.title} {self.status}>"


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(24), unique=True, nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    seller_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    price = db.Column(db.Numeric(8, 2), nullable=False)
    status = db.Column(db.String(16), nullable=False, default="待发货", index=True)
    # 待发货（买家已下单，卖家未确认）/ 已交付（卖家确认面交）/ 已完成 / 已取消
    contact = db.Column(db.String(60), nullable=False, default="")
    remark = db.Column(db.String(120), nullable=False, default="")
    cancel_reason = db.Column(db.String(120), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    shipped_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    cancelled_at = db.Column(db.DateTime, nullable=True)

    product = db.relationship("Product", lazy="joined")
    buyer = db.relationship("User", foreign_keys=[buyer_id], lazy="joined")
    seller = db.relationship("User", foreign_keys=[seller_id], lazy="joined")

    @property
    def status_step(self) -> int:
        """详情页进度条：待发货=1，已交付=2，已完成=3；已取消=0。"""
        return {"待发货": 1, "已交付": 2, "已完成": 3}.get(self.status, 0)

    @property
    def active(self) -> bool:
        return self.status in ("待发货", "已交付")


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    target_type = db.Column(db.String(8), nullable=False, index=True)  # product / want
    target_id = db.Column(db.Integer, nullable=False, index=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    content = db.Column(db.String(300), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    sender = db.relationship("User", lazy="joined")


class WantPost(db.Model):
    __tablename__ = "want_posts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    title = db.Column(db.String(60), nullable=False)
    budget = db.Column(db.Numeric(8, 2), nullable=False)
    description = db.Column(db.String(300), nullable=False, default="")
    status = db.Column(db.String(16), nullable=False, default="征集中", index=True)  # 征集中 / 已成交 / 已关闭
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    user = db.relationship("User", back_populates="want_posts", lazy="joined")
    category = db.relationship("Category", lazy="joined")


class CreditLog(db.Model):
    __tablename__ = "credit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    delta = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(80), nullable=False)
    order_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    user = db.relationship("User", lazy="joined")
