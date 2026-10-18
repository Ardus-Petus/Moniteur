from abc import ABC, abstractmethod
from typing import Callable, Any

class AppMetier(ABC):
    def __init__(self, context:dict[str, Any]):
        self.context= context
        self.putgui: Callable[[str, Any], None] = context['putgui']
        self.getgui: Callable[[str, Any, float], Any] = context['getgui']

    @abstractmethod
    def run(self):
        pass