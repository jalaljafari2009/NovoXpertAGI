"""Reader 21101 over one panel, through lib/reader.py unchanged. python -B read_v110.py dev2|main|prev"""
from lane110 import *
import reader
if __name__ == "__main__":
    begin(sys.argv[1])
    reader.read(SPLITS[sys.argv[1]]["folder"], READER)
