import os,time,socket
from redis import Redis
from rq import Queue
r=Redis.from_url(os.environ['BKC_JOB_QUEUE_URL'])
for name in ['bkc','bkc-slow']:
 j=Queue(name,connection=r).enqueue(socket.gethostname,job_timeout=30,result_ttl=120)
 for attempt in range(30):
  status=j.get_status(refresh=True)
  if status in ['finished','failed']:break
  time.sleep(1)
 assert status=='finished',(name,status)
 print(name,'executed health job on',j.result)
 j.delete()
