from abc import ABC, abstractmethod
from typing import List, Optional

from domain.user import User


class UserRepository(ABC):

    @abstractmethod
    def get_all(self) -> List[User]:
        ...

    @abstractmethod
    def get_by_id(self, user_id: int) -> Optional[User]:
        ...

    @abstractmethod
    def get_by_email(self, email: str) -> Optional[User]:
        ...

    @abstractmethod
    def create(self, data: dict) -> User:
        ...

    @abstractmethod
    def update(self, user_id: int, data: dict) -> Optional[User]:
        ...

    @abstractmethod
    def delete(self, user_id: int) -> bool:
        ...
