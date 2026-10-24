"""Small dependency-free HTTP client; no access to simulator objects."""
import argparse
import json
from urllib.request import Request,urlopen


class AgentClient:
    def __init__(self,url='http://127.0.0.1:8782'):
        self.url=url.rstrip('/')
    def request(self,path,body=None):
        request=Request(self.url+path,data=None if body is None else json.dumps(body,allow_nan=False).encode(),
                        headers={'Content-Type':'application/json'})
        with urlopen(request,timeout=600) as response:return json.load(response)
    def observe(self):return self.request('/observe')
    def reset(self):return self.request('/reset',{})
    def step(self,action):
        r=self.request('/step',action)
        return r['observation'],r['reward'],r['terminated'],r['truncated'],r['info']


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--url',default='http://127.0.0.1:8782');p.add_argument('--run-baseline',action='store_true')
    args=p.parse_args();client=AgentClient(args.url)
    if args.run_baseline:
        import sys
        from pathlib import Path
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from labenv.baseline import run_policy
        print(run_policy(client))
    else:print(json.dumps(client.observe(),indent=2))
