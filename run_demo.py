"""Synthetic QA only. Defaults to loopback; opt in to LAN with --lan."""
import argparse, os, secrets
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--lan',action='store_true',help='Bind all interfaces for synthetic QA on a trusted private network. Never expose to the public Internet.');args=parser.parse_args()
 os.environ['LAB_DEMO']='1'
 for key,value in {'LAB_DB':'data/demo.sqlite3','LAB_INVITE_CODE':secrets.token_urlsafe(12),'LAB_ADMIN_TOKEN':secrets.token_urlsafe(24)}.items():os.environ.setdefault(key,value)
 print('DEMO ONLY · synthetic test accounts, not research data')
 print('Invite:',os.environ['LAB_INVITE_CODE']);print('Admin:',os.environ['LAB_ADMIN_TOKEN']);print('Open: http://localhost:7860',flush=True)
 if args.lan:print('LAN enabled: trusted network only; firewall restrict inbound access. No real participant data.',flush=True)
 import uvicorn
 uvicorn.run('app:app',host='0.0.0.0' if args.lan else '127.0.0.1',port=7860,workers=1)
