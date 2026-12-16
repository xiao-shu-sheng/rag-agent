"""
导入os/redis
  ↓
读取环境变量REDIS_URL
  ↓
创建全局redis_client(懒链接，导入时不真正链接)
  ↓
定义check_redis()：调用ping()做健康检查
"""

import os
import redis


# 从环境变量中读取redis链接串，格式如
# redis://:password@host:6379/0或者redis://host:6379/0
# decode_response=True：把Redis返回的bytes自动解码为str
# 避免业务代码里到处写.decode()：代价是无法直接存取二进制数据

redis_client = redis.Redis.from_url(
  os.getenv('REDIS_URL'),
  decode_response=True
)

# 健康检查函数：向Redis发送PING，正常返回True，异常则抛出
# 典型用法：在fastapi的/health路由中调用，或者作为k8s readiness/liveness探针
def check_redis():
  return redis_client.ping()