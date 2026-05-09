from database import SessionLocal
from auth.models import Account
from auth.utils import hash_password

db = SessionLocal()
u = db.query(Account).filter(Account.username == "testadmin").first()
if not u:
    u = Account(username="testadmin", email="test@test.com", hashed_password=hash_password("password"))
    db.add(u)
    db.commit()
    print("Created testadmin")
else:
    u.hashed_password = hash_password("password")
    db.commit()
    print("Updated testadmin")
db.close()
