# =============================================================================
# app/models/chat.py
# 聊天系统 ORM 模型：User → ChatSession → ChatMessage
# 依赖：SQLAlchemy 2.x + PostgreSQL（psycopg）
# =============================================================================

import uuid
from sqlalchemy import (
  Column, # 列定义
  String, # VARCHAR(n)
  Text, # 无长度上限文本
  DateTime, # 时间戳
  Date, # 纯日期，生日用
  ForeignKey, # 外键约束
  BigInteger, # BigInt, 消息表自主增长键
  Index, # 显式索引
  CheckConstraint, # 取消约束
)
from sqlalchemy.dialects.postgresql import UUID  # PostgreSQL 原生 UUID 类型
from sqlalchemy.orm import relationship          # ORM 导航关系
from sqlalchemy.sql import func                  # SQL 函数（now() 等）
from app.database.postgres import Base           # 上文定义的 DeclarativeBase

# =============================================================================
# 1. User 表
# =============================================================================