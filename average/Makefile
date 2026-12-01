NASM ?= nasm
CC ?= gcc

NASMFLAGS ?= -f elf64
LDFLAGS ?= -no-pie

TARGET := average
OBJECT := main.o
SOURCE := main.asm
ARGS ?= data.txt

.PHONY: all run clean

all: $(TARGET)

$(OBJECT): $(SOURCE)
	$(NASM) $(NASMFLAGS) $< -o $@

$(TARGET): $(OBJECT)
	$(CC) $(LDFLAGS) $^ -o $@

run: $(TARGET)
	./$(TARGET) $(ARGS)

clean:
	rm -f $(OBJECT) $(TARGET)
