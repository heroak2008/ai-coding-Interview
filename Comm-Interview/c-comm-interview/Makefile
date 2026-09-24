CC = gcc
CFLAGS = -Wall -Wextra -std=c99 -g
IFLAGS = -Iinclude

SRC_DIR = src
TEST_DIR = tests
INC_DIR = include

SRCS = $(SRC_DIR)/protocol.c $(SRC_DIR)/channel.c $(SRC_DIR)/client.c \
       $(SRC_DIR)/server.c $(SRC_DIR)/heartbeat.c $(SRC_DIR)/fragment.c

all: test_basic test_extended

test_basic: $(TEST_DIR)/test_basic.c $(SRCS)
	$(CC) $(CFLAGS) $(IFLAGS) -o $@ $(TEST_DIR)/test_basic.c $(SRCS)

test_extended: $(TEST_DIR)/test_extended.c $(SRCS)
	$(CC) $(CFLAGS) $(IFLAGS) -o $@ $(TEST_DIR)/test_extended.c $(SRCS)

test: all
	./test_basic
	./test_extended

clean:
	rm -f test_basic test_extended

.PHONY: all test clean