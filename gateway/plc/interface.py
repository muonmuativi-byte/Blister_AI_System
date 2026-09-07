from abc import ABC, abstractmethod


class PLCInterface(ABC):

    @abstractmethod
    def read_data(self):
        pass