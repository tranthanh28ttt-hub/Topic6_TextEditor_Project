
#include <iostream>
#include <string>
#include <sstream>
#include <vector>
#include <cmath>
#include <cctype>
#include <stdexcept>
#include <algorithm>

static std::string hexDecode(const std::string& in) {
    std::string out;
    if (in.size() % 2) throw std::runtime_error("Invalid hex input");
    for (size_t i=0; i<in.size(); i+=2) {
        unsigned int value = 0;
        std::stringstream ss; ss << std::hex << in.substr(i,2); ss >> value;
        out.push_back(static_cast<char>(value));
    }
    return out;
}
static std::string hexEncode(const std::string& in) {
    static const char* h="0123456789abcdef";
    std::string out; out.reserve(in.size()*2);
    for (unsigned char c: in) { out.push_back(h[c>>4]); out.push_back(h[c&15]); }
    return out;
}

struct LineNode {
    std::string value;
    LineNode *prev, *next;
    explicit LineNode(const std::string& s=""): value(s), prev(nullptr), next(nullptr) {}
};

class TextBuffer {
    LineNode *head, *tail;
    size_t lineCount;

    struct Location { LineNode* node; size_t column; };

    Location locate(size_t offset) const {
        LineNode* p = head;
        size_t remaining = offset;
        while (p) {
            if (remaining <= p->value.size()) return {p, remaining};
            remaining -= p->value.size();
            if (!p->next) {
                if (remaining == 0) return {p, p->value.size()};
                throw std::out_of_range("Position outside text");
            }
            --remaining; // account for the newline between adjacent lines
            p = p->next;
        }
        throw std::out_of_range("Position outside text");
    }

    void insertAfter(LineNode* at, LineNode* node) {
        node->prev = at;
        node->next = at ? at->next : head;
        if (node->next) node->next->prev = node;
        else tail = node;
        if (at) at->next = node;
        else head = node;
        ++lineCount;
    }

    void eraseNode(LineNode* node) {
        if (node->prev) node->prev->next = node->next;
        else head = node->next;
        if (node->next) node->next->prev = node->prev;
        else tail = node->prev;
        delete node;
        --lineCount;
    }

public:
    TextBuffer(): head(nullptr), tail(nullptr), lineCount(0) { setText(""); }
    ~TextBuffer(){ clear(); }

    void clear() {
        LineNode* p=head;
        while(p){ LineNode* n=p->next; delete p; p=n; }
        head=tail=nullptr; lineCount=0;
    }

    void setText(const std::string& s) {
        clear();
        size_t begin = 0;
        for (size_t i = 0; i < s.size(); ++i) {
            if (s[i] == '\n') {
                appendLine(s.substr(begin, i - begin));
                begin = i + 1;
            }
        }
        appendLine(s.substr(begin));
    }

    // O(1) pointer work per appended line; constructing the supplied string is O(L).
    void appendLine(const std::string& s) {
        LineNode* n=new LineNode(s);
        if(!head) head=tail=n;
        else { tail->next=n; n->prev=tail; tail=n; }
        ++lineCount;
    }

    // O(N): serialization is needed only when the complete text is requested.
    std::string getText() const {
        std::string out;
        for (LineNode* p=head; p; p=p->next) {
            if (p != head) out += '\n';
            out += p->value;
        }
        return out;
    }

    size_t size() const {
        size_t total = lineCount ? lineCount - 1 : 0;
        for (LineNode* p=head; p; p=p->next) total += p->value.size();
        return total;
    }

    // Moving to an adjacent known line node is O(1).
    void moveCursorLine(LineNode*& cursor, int direction) const {
        if(!cursor) cursor=head;
        else if(direction<0 && cursor->prev) cursor=cursor->prev;
        else if(direction>0 && cursor->next) cursor=cursor->next;
    }

    // Locate the affected line(s), then edit nodes directly. Locating an absolute
    // byte offset is O(number of lines); string movement within a line is O(line length).
    void replaceRange(size_t pos, size_t len, const std::string& replacement) {
        const size_t currentSize = size();
        if (pos > currentSize || len > currentSize - pos)
            throw std::out_of_range("Edit range outside text");

        Location first = locate(pos);
        Location last = locate(pos + len);
        LineNode* startNode = first.node;
        LineNode* endNode = last.node;

        const std::string prefix = startNode->value.substr(0, first.column);
        const std::string suffix = endNode->value.substr(last.column);

        if (startNode == endNode) {
            startNode->value = prefix;
        } else {
            LineNode* node = startNode->next;
            while (node) {
                LineNode* next = node->next;
                bool reachedEnd = (node == endNode);
                eraseNode(node);
                if (reachedEnd) break;
                node = next;
            }
            startNode->value = prefix;
        }

        // Rebuild only the affected line segment, not the entire text buffer.
        std::string inserted = replacement + suffix;
        size_t begin = 0;
        while (true) {
            size_t newline = inserted.find('\n', begin);
            if (newline == std::string::npos) {
                startNode->value += inserted.substr(begin);
                break;
            }
            startNode->value += inserted.substr(begin, newline - begin);
            LineNode* nextLine = new LineNode();
            insertAfter(startNode, nextLine);
            startNode = nextLine;
            begin = newline + 1;
        }
    }
};
struct Operation {
    size_t position;
    std::string removedText, insertedText;
    Operation(): position(0) {}
    Operation(size_t p,const std::string& r,const std::string& i):position(p),removedText(r),insertedText(i){}
};

template<typename T>
class LinkedStack {
    struct Node { T value; Node* next; Node(const T& v,Node* n):value(v),next(n){} };
    Node* topNode; size_t count; size_t capacity;
    void discardBottom(){
        if(!topNode)return;
        if(count==1){delete topNode;topNode=nullptr;count=0;return;}
        Node* p=topNode;
        while(p->next && p->next->next)p=p->next;
        delete p->next; p->next=nullptr; --count;
    }
public:
    explicit LinkedStack(size_t cap=100):topNode(nullptr),count(0),capacity(cap){}
    ~LinkedStack(){clear();}
    void clear(){while(topNode){Node* n=topNode;topNode=topNode->next;delete n;}count=0;}
    bool empty()const{return topNode==nullptr;}
    size_t size()const{return count;}
    // Time O(1) normally; O(H) when full to evict the oldest node. Space O(1) per item.
    void push(const T& v){if(capacity && count==capacity)discardBottom();topNode=new Node(v,topNode);++count;}
    T pop(){if(empty())throw std::runtime_error("Stack is empty");Node* n=topNode;T v=n->value;topNode=n->next;delete n;--count;return v;}
};

template<typename T>
class BoundedDeque {
    std::vector<T> data; size_t frontIndex, count, capacity;
public:
    explicit BoundedDeque(size_t cap):data(cap),frontIndex(0),count(0),capacity(cap){}
    void pushBack(const T& v){
        if(!capacity)return;
        if(count==capacity){frontIndex=(frontIndex+1)%capacity;--count;}
        data[(frontIndex+count)%capacity]=v;++count;
    }
    size_t size()const{return count;}
};

class Editor {
    TextBuffer buffer;
    LinkedStack<Operation> undoStack, redoStack;
    BoundedDeque<Operation> recent;
    void apply(const Operation& op){buffer.replaceRange(op.position,op.removedText.size(),op.insertedText);}
public:
    Editor():recent(100){}
    void setText(const std::string& s){buffer.setText(s);undoStack.clear();redoStack.clear();}
    std::string getText()const{return buffer.getText();}
    void insert(size_t p,const std::string& s){
        if(p>buffer.size())throw std::out_of_range("Insert position outside text");
        Operation op(p,"",s); apply(op); undoStack.push(op); redoStack.clear(); recent.pushBack(op);
    }
    void erase(size_t p,size_t len){
        std::string cur=buffer.getText();
        if(p>cur.size())throw std::out_of_range("Delete position outside text");
        std::string removed=cur.substr(p,len);
        Operation op(p,removed,""); apply(op); undoStack.push(op); redoStack.clear(); recent.pushBack(op);
    }
    // Apply one atomic edit so Undo/Redo restores both the removed and inserted text.
    // Positions and lengths are UTF-8 byte offsets, matching std::string storage.
    void edit(size_t p,size_t len,const std::string& replacement){
        std::string cur=buffer.getText();
        if(p>cur.size() || p+len>cur.size()) throw std::out_of_range("Edit range outside text");
        std::string removed=cur.substr(p,len);
        Operation op(p,removed,replacement);
        apply(op); undoStack.push(op); redoStack.clear(); recent.pushBack(op);
    }
    bool undo(){
        if(undoStack.empty())return false;
        Operation op=undoStack.pop();
        Operation inverse(op.position,op.insertedText,op.removedText);
        apply(inverse); redoStack.push(op); return true;
    }
    bool redo(){
        if(redoStack.empty())return false;
        Operation op=redoStack.pop(); apply(op); undoStack.push(op); return true;
    }
    std::string replaceAll(const std::string& oldS,const std::string& newS){
        if(oldS.empty())return "Search string cannot be empty";
        std::string cur=buffer.getText(), result; size_t pos=0, found, count=0;
        while((found=cur.find(oldS,pos))!=std::string::npos){result+=cur.substr(pos,found-pos);result+=newS;pos=found+oldS.size();++count;}
        result+=cur.substr(pos);
        if(count){Operation op(0,cur,result);apply(op);undoStack.push(op);redoStack.clear();recent.pushBack(op);}
        return std::to_string(count);
    }
    size_t historySize()const{return recent.size();}
    size_t undoSize()const{return undoStack.size();}
    size_t redoSize()const{return redoStack.size();}
};

// Time O(N), auxiliary space O(N): each bracket is pushed or popped at most once.
static bool bracketsMatch(const std::string& s, std::string& message) {
    std::vector<char> st;
    for(size_t i=0;i<s.size();++i){
        char c=s[i];
        if(c=='('||c=='['||c=='{') st.push_back(c);
        else if(c==')'||c==']'||c=='}'){
            if(st.empty()){message="Unexpected closing bracket at position "+std::to_string(i);return false;}
            char o=st.back();st.pop_back();
            if(!((o=='('&&c==')')||(o=='['&&c==']')||(o=='{'&&c=='}'))){message="Mismatched bracket at position "+std::to_string(i);return false;}
        }
    }
    if(!st.empty()){message="Unclosed opening bracket(s)";return false;}
    message="Balanced";return true;
}

struct Token { std::string value; bool number=false; };
static int precedence(const std::string& op){
    if(op=="u-") return 4;
    if(op=="^") return 3;
    if(op=="*"||op=="/") return 2;
    if(op=="+"||op=="-") return 1;
    return 0;
}
static bool rightAssoc(const std::string& op){return op=="^"||op=="u-";}
static std::vector<Token> tokenize(const std::string& expr){
    std::vector<Token> t; size_t i=0;
    while(i<expr.size()){
        if(std::isspace((unsigned char)expr[i])){++i;continue;}
        if(std::isdigit((unsigned char)expr[i])||expr[i]=='.'){
            size_t j=i+1; while(j<expr.size()&&(std::isdigit((unsigned char)expr[j])||expr[j]=='.'))++j;
            t.push_back({expr.substr(i,j-i),true});i=j;
        } else if(std::isalpha((unsigned char)expr[i])||expr[i]=='_'){
            size_t j=i+1;while(j<expr.size()&&(std::isalnum((unsigned char)expr[j])||expr[j]=='_'))++j;
            t.push_back({expr.substr(i,j-i),false});i=j;
        } else {t.push_back({expr.substr(i,1),false});++i;}
    }
    return t;
}
// Time O(T), auxiliary space O(T): every token enters/leaves the operator stack at most once.
static std::vector<std::string> toPostfix(const std::string& expr){
    auto tokens=tokenize(expr); std::vector<std::string> out, ops;
    bool expectOperand=true;
    for(size_t i=0;i<tokens.size();++i){
        std::string x=tokens[i].value;
        if(tokens[i].number){out.push_back(x);expectOperand=false;}
        else if(std::isalpha((unsigned char)x[0])||x[0]=='_'){
            if(x=="sin"||x=="cos"||x=="tan"||x=="log"||x=="sqrt"||x=="abs")ops.push_back(x);
            else {out.push_back(x);expectOperand=false;}
        } else if(x=="("){ops.push_back(x);expectOperand=true;}
        else if(x==")"){
            while(!ops.empty()&&ops.back()!="("){out.push_back(ops.back());ops.pop_back();}
            if(ops.empty())throw std::runtime_error("Mismatched parentheses");
            ops.pop_back();
            if(!ops.empty()&&(ops.back()=="sin"||ops.back()=="cos"||ops.back()=="tan"||ops.back()=="log"||ops.back()=="sqrt"||ops.back()=="abs")){out.push_back(ops.back());ops.pop_back();}
            expectOperand=false;
        } else if(x=="+"||x=="-"||x=="*"||x=="/"||x=="^"){
            if(expectOperand && x=="-")x="u-";
            else if(expectOperand)throw std::runtime_error("Operator without left operand");
            while(!ops.empty()&&ops.back()!="("&&
                (precedence(ops.back())>precedence(x)||(precedence(ops.back())==precedence(x)&&!rightAssoc(x)))){
                out.push_back(ops.back());ops.pop_back();
            }
            ops.push_back(x);expectOperand=true;
        } else throw std::runtime_error("Unknown token: "+x);
    }
    if(expectOperand&&!tokens.empty())throw std::runtime_error("Expression ends with an operator");
    while(!ops.empty()){if(ops.back()=="(")throw std::runtime_error("Mismatched parentheses");out.push_back(ops.back());ops.pop_back();}
    return out;
}
// Time O(T), auxiliary space O(T): each postfix token is processed once.
static double evaluate(const std::string& expr,const std::string& vars=""){
    std::vector<std::string> postfix=toPostfix(expr); std::vector<double> st;
    std::stringstream vs(vars); std::string pair;
    std::vector<std::pair<std::string,double>> values;
    while(std::getline(vs,pair,';')){size_t p=pair.find('=');if(p!=std::string::npos)values.push_back({pair.substr(0,p),std::stod(pair.substr(p+1))});}
    for(const auto& x:postfix){
        if(x=="u-"){if(st.empty())throw std::runtime_error("Missing operand");st.back()=-st.back();}
        else if(x=="+"||x=="-"||x=="*"||x=="/"||x=="^"){
            if(st.size()<2)throw std::runtime_error("Missing operand");
            double b=st.back();st.pop_back();double a=st.back();st.pop_back();
            if(x=="+")st.push_back(a+b);else if(x=="-")st.push_back(a-b);else if(x=="*")st.push_back(a*b);
            else if(x=="/"){if(b==0)throw std::runtime_error("Division by zero");st.push_back(a/b);}else st.push_back(std::pow(a,b));
        } else if(x=="sin"||x=="cos"||x=="tan"||x=="log"||x=="sqrt"||x=="abs"){
            if(st.empty()) throw std::runtime_error("Missing function argument");
            double a=st.back(); st.pop_back();
            if(x=="sin")st.push_back(std::sin(a));else if(x=="cos")st.push_back(std::cos(a));else if(x=="tan")st.push_back(std::tan(a));
            else if(x=="log"){if(a<=0)throw std::runtime_error("log domain error");st.push_back(std::log(a));}
            else if(x=="sqrt"){if(a<0)throw std::runtime_error("sqrt domain error");st.push_back(std::sqrt(a));}else st.push_back(std::fabs(a));
        } else {
            try{size_t used=0;double v=std::stod(x,&used);if(used==x.size()){st.push_back(v);continue;}}catch(...){}
            bool found=false;for(auto &kv:values)if(kv.first==x){st.push_back(kv.second);found=true;break;}
            if(!found)throw std::runtime_error("Unknown variable: "+x);
        }
    }
    if(st.size()!=1) throw std::runtime_error("Invalid expression");
    return st.back();
}

int main(){
    Editor editor; std::string line;
    while(std::getline(std::cin,line)){
        if(line=="QUIT")break;
        std::istringstream in(line);std::string cmd;in>>cmd;
        try{
            if(cmd=="SET"){std::string h;in>>h;editor.setText(hexDecode(h));std::cout<<"OK\n";}
            else if(cmd=="GET")std::cout<<hexEncode(editor.getText())<<"\n";
            else if(cmd=="INSERT"){size_t p;std::string h;in>>p>>h;editor.insert(p,hexDecode(h));std::cout<<"OK\n";}
            else if(cmd=="DELETE"){size_t p,n;in>>p>>n;editor.erase(p,n);std::cout<<"OK\n";}
            else if(cmd=="EDIT"){size_t p,n;std::string h;in>>p>>n>>h;editor.edit(p,n,hexDecode(h));std::cout<<"OK\n";}
            else if(cmd=="UNDO")std::cout<<(editor.undo()?"1":"0")<<"\n";
            else if(cmd=="REDO")std::cout<<(editor.redo()?"1":"0")<<"\n";
            else if(cmd=="REPLACE"){std::string a,b;in>>a>>b;std::cout<<editor.replaceAll(hexDecode(a),hexDecode(b))<<"\n";}
            else if(cmd=="BRACKETS"){std::string h;in>>h;std::string msg;bool ok=bracketsMatch(hexDecode(h),msg);std::cout<<(ok?"1 ":"0 ")<<hexEncode(msg)<<"\n";}
            else if(cmd=="CALC"){std::string h,v;in>>h;in>>v;double ans=evaluate(hexDecode(h),v=="-"?"":v);std::cout.precision(15);std::cout<<ans<<"\n";}
            else if(cmd=="POSTFIX"){std::string h;in>>h;auto p=toPostfix(hexDecode(h));std::string out;for(auto &x:p){if(!out.empty())out+=" ";out+=x;}std::cout<<hexEncode(out)<<"\n";}
            else std::cout<<"ERR Unknown command\n";
        }catch(const std::exception& e){std::cout<<"ERR "<<hexEncode(e.what())<<"\n";}
    }
    return 0;
}
