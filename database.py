from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, DBUser, DBExpense

class DatabaseManager:
    def __init__(self, db_url="sqlite:///expenses.db"):
        self.engine = create_engine(db_url)
        # Correctly bind the metadata to create tables
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def update_user_budget(self, user_id, new_limit):
        session = self.Session()
        try:
            user = session.query(DBUser).filter_by(id=user_id).first()
            if user:
                user.budget_limit = new_limit
                session.commit()
                return True
            return False
        except Exception:
            session.rollback()
            return False
        finally:
            session.close()
