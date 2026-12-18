
"""Repeatable Python benchmark for middle insertion/deletion.

Both structures receive the same logical workload. Linked-list measurements include
finding the middle node; pointer rewiring after locating the node is O(1). Dynamic
array measurements include shifting elements. Five repetitions are recorded.
This is a Python data-structure comparison, not a direct C++ core benchmark.
"""
import csv, os, statistics, time
import matplotlib.pyplot as plt

class Node:
    __slots__=("value","prev","next")
    def __init__(self,value):
        self.value=value; self.prev=None; self.next=None

class DoublyLinkedList:
    def __init__(self,text):
        self.head=None; self.tail=None; self.length=0
        for ch in text:self.append(ch)
    def append(self,value):
        node=Node(value)
        if self.tail:
            self.tail.next=node;node.prev=self.tail;self.tail=node
        else:self.head=self.tail=node
        self.length+=1
    def node_at(self,index):
        if index<0 or index>=self.length:raise IndexError(index)
        if index<self.length//2:
            p=self.head
            for _ in range(index):p=p.next
        else:
            p=self.tail
            for _ in range(self.length-1-index):p=p.prev
        return p
    def insert_delete_middle(self,iterations):
        for _ in range(iterations):
            index=self.length//2
            right=self.node_at(index)
            left=right.prev
            node=Node("X");node.prev=left;node.next=right
            if left:left.next=node
            else:self.head=node
            right.prev=node;self.length+=1
            # Delete the inserted node immediately.
            if node.prev:node.prev.next=node.next
            else:self.head=node.next
            if node.next:node.next.prev=node.prev
            else:self.tail=node.prev
            self.length-=1

def array_insert_delete(text,iterations):
    arr=list(text)
    for _ in range(iterations):
        mid=len(arr)//2
        arr.insert(mid,"X");arr.pop(mid)
    return len(arr)

def main():
    sizes=[1000,5000,10000,20000,50000]
    rows=[]
    for n in sizes:
        text="a"*n
        for name,fn in [
            ("Doubly linked list (including node lookup)",lambda: DoublyLinkedList(text).insert_delete_middle(100)),
            ("Dynamic array (Python list)",lambda: array_insert_delete(text,100))
        ]:
            samples=[]
            for _ in range(5):
                start=time.perf_counter();fn();samples.append(time.perf_counter()-start)
            rows.append({"n":n,"structure":name,"operations_per_run":100,
                         "repetitions":5,"mean_seconds":statistics.mean(samples),
                         "std_seconds":statistics.stdev(samples)})
    out=os.path.join(os.path.dirname(__file__),"..","results")
    os.makedirs(out,exist_ok=True)
    with open(os.path.join(out,"benchmark.csv"),"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    plt.figure(figsize=(9,5.5))
    for name in sorted({r["structure"] for r in rows}):
        subset=[r for r in rows if r["structure"]==name]
        plt.errorbar([r["n"] for r in subset],[r["mean_seconds"] for r in subset],
                     yerr=[r["std_seconds"] for r in subset],marker="o",capsize=3,label=name)
    plt.xlabel("Text size (characters)");plt.ylabel("Mean elapsed time (seconds)")
    plt.title("Middle insertion + deletion: linked list vs dynamic array")
    plt.grid(True,alpha=.25);plt.legend();plt.tight_layout()
    plt.savefig(os.path.join(out,"benchmark.png"),dpi=180);plt.close()
    print("Benchmark complete: 5 sizes × 2 structures × 5 repetitions.")
if __name__=="__main__":main()
