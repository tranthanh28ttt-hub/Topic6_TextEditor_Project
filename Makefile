CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra
TARGET = cpp/build/text_editor_core
all: $(TARGET)
$(TARGET): cpp/src/main.cpp
	mkdir -p cpp/build
	$(CXX) $(CXXFLAGS) $< -o $@
test: all
	python -m unittest discover -s cpp/tests -p 'test_*.py' -v
benchmark:
	python python/benchmark.py
run: all
	python python/app.py
clean:
	rm -rf cpp/build
.PHONY: all test benchmark run clean
