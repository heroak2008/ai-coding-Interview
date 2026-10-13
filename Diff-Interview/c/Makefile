CC = gcc
CFLAGS = -Wall -Wextra -std=c99 -g
IFLAGS = -Iinclude

SRC_DIR = src
TEST_DIR = tests
INC_DIR = include

SRCS = $(SRC_DIR)/lcs.c $(SRC_DIR)/diff.c $(SRC_DIR)/stats.c \
       $(SRC_DIR)/unified.c $(SRC_DIR)/words.c $(SRC_DIR)/html.c \
       $(SRC_DIR)/similarity.c

all: test_basic test_extended

test_basic: $(TEST_DIR)/test_basic.c $(SRCS)
	$(CC) $(CFLAGS) $(IFLAGS) -o $@ $(TEST_DIR)/test_basic.c $(SRCS) -lm

test_extended: $(TEST_DIR)/test_extended.c $(SRCS)
	$(CC) $(CFLAGS) $(IFLAGS) -o $@ $(TEST_DIR)/test_extended.c $(SRCS) -lm

test: all
	./test_basic
	./test_extended

clean:
	rm -f test_basic test_extended

.PHONY: all test clean