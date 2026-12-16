"""
导入依赖
  ↓
读取环境变量POSTGRES_URI
  ↓
创建 SQLAlchemy Engine(连接池)
  ↓
创建SessionLocal类(会话工厂)
  ↓
定义Base类(ORM模型基类)
  ↓
定义get_db函数(FastAPI依赖，数据库会话生成器)
  ↓
创建checkpoint_poop(psycopg独立连接池，autocommit)
"""
# 运行时两套连接池并存：SQLAIchemy的engine池用于常规ORM读写，
# checkpoint_pool用于需要autocommit的场景(典型是langchain/langgraph的checkpoint持久化)

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker,DeclarativeBase
from pyscopg_pool import ConnectionPool

# 从环境变量读取 PostgreSQL 连接串，格式如：
# postgresql+psycopg://user:password@host:5432/dbname
# 若未设置则为 None，后续 create_engine 会直接报错，属于"启动即失败"的快速暴露策略
DATABASE_URL = os.getenv("POSTGRES_URI")

# 创建SQLAIchemy引擎（内含连接池）
# pool_pre_ping=True:每次从池中读取连接前先ping一次，自动剔除失效连接，防止长连接被数据库断开后报错
# pool_size=10:池中常驻连接数
# max_overflow=20:高峰期允许额外创建的连接数，峰值上限=10+20=30
engine = create_engine(
  DATABASE_URL,
  pool_pre_ping=True,
  pool_size=10,
  max_overflow=20
)

# 创建会话工厂：每次调用SessionLocal()生成一个独立的session实例
# autoflush=False:查询前不自动flush待提交的变更，由业务显示控制
# aotocommit=False: 不自动提交，事务边界由业务代码commit/rollback控制
SessionLocal = sessionmaker(
  bind=engine,
  autoflush=False,
  aotocommit=False
)


# 定义ORM声明式基类(SQLAlchemy2.0风格)
# 所有模型类继承Base,元数据(表结构)自动注册到Base.metadata
class Base(DeclarativeBase):
  pass


# FastAPI 依赖注入函数：每次请求调用一次
# yield之前：创建Session并注入给路由函数
# yield之后(finally)：无论请求成功或者异常，都关闭session，归还给连接池
def get_db():
  db = SessionLocal()
  try:
    yield db
  finally:
    db.close()


# 独立的psycopg连接池(不走SQLAIchemy)
# min_size=1：最少保持1个连接
# max_size=10：最多保持10个连接
# kwargs={autocommit: True}：每个连接开启自动提交模式
# 典型用途：langchain的postgresSave/checkpoint存储
checkpoint_pool=ConnectionPool(
  conninfo=DATABASE_URL,
  min_size=1,
  max_size=10,
  kwargs={'autocommit': True}
)