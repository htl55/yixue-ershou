"""创新功能：信用评分（完成交易 +2，全部变更留痕可查）。"""
from datetime import datetime

from ..extensions import db
from ..models import CreditLog, User

TRADE_BONUS = 2  # 每完成一笔交易，买家与卖家各 +2 分

LEVELS = (
    (110, "信誉极佳", "excellent"),
    (100, "信用良好", "good"),
    (80, "信用一般", "normal"),
)


def level_of(score: int):
    for threshold, name, cls in LEVELS:
        if score >= threshold:
            return name, cls
    return "需改进", "low"


def award(user_id: int, delta: int, reason: str, order_id: int | None = None) -> None:
    """调整信用分并写入变更日志（同一事务内由调用方提交）。"""
    user = db.session.get(User, user_id)
    if user is None:
        return
    user.credit_score = max(0, user.credit_score + delta)
    db.session.add(
        CreditLog(user_id=user_id, delta=delta, reason=reason, order_id=order_id, created_at=datetime.now())
    )
