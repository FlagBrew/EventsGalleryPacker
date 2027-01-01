rwildcard=$(foreach d,$(wildcard $(1:=/*)),$(call rwildcard,$d,$2) $(filter $(subst *,%,$2),$d))
.SECONDEXPANSION:

CC	:=	gcc
CXX	:=	g++

SOURCES				:=	source
INCLUDES			:=	include
NOFORMAT_INCLUDES	:=	core/include \
						core/include/enums \
						core/include/personal \
						core/include/pkx \
						core/include/sav \
						core/include/utils \
						core/include/wcx \
						core/memecrypto

NOFORMAT_SOURCES	:=	core/source/i18n \
						core/source/personal \
						core/source/pkx \
						core/source/sav \
						core/source/utils \
						core/source/wcx \
						core/memecrypto

CFILES		:=	$(patsubst ./%,%,$(foreach dir,$(SOURCES),$(call rwildcard,$(dir),*.c))) $(patsubst ./%,%,$(foreach dir,$(NOFORMAT_SOURCES),$(call rwildcard,$(dir),*.c)))
CPPFILES	:=	$(patsubst ./%,%,$(foreach dir,$(SOURCES),$(call rwildcard,$(dir),*.cpp))) $(patsubst ./%,%,$(foreach dir,$(NOFORMAT_SOURCES),$(call rwildcard,$(dir),*.cpp)))
EXEC_NAME	:=	gallerypack
BUILD		:=	build

CFLAGS		:=	-O3 -ffunction-sections -fdata-sections $(foreach dir, $(INCLUDES), -I$(CURDIR)/$(dir)) $(foreach dir, $(NOFORMAT_INCLUDES), -I$(CURDIR)/$(dir)) -flto
CXXFLAGS	:=	$(CFLAGS) -std=gnu++20

OFILES			:=	$(CFILES:.c=.c.o) $(CPPFILES:.cpp=.cpp.o)
BUILD_OFILES	:=	$(subst //,/,$(subst /../,/__PrEvDiR/,$(subst /,//, $(OFILES))))
BUILD_OFILES	:=	$(patsubst ../%,__PrEvDiR/%,$(BUILD_OFILES))
BUILD_OFILES	:=	$(addprefix $(BUILD)/, $(BUILD_OFILES))
DEPSFILES		:=	$(BUILD_OFILES:.o=.d)

LD		:=	$(if $(CPPFILES),$(CXX),$(CC))
LDFLAGS	:=	-lbz2 -flto

# Windows sets OS=Windows_NT by itself, other systems don't set it
ifeq ($(OS),)
OS	:=	$(shell uname -s)
endif

ifeq ($(OS),Windows_NT)
EXEC_NAME	:=	gallerypack.exe
endif

# macOS doesn't support static executables. It ships libbz2 and libc++ though
ifneq ($(OS),Darwin)
LDFLAGS	+=	-static
endif

.PHONY: all clean

all: $(EXEC_NAME)

clean:
	@rm -rf $(BUILD)
	@rm -f $(EXEC_NAME)

$(EXEC_NAME): $(BUILD_OFILES)
	$(LD) $(BUILD_OFILES) $(LDFLAGS) -o $@
	strip $@

$(BUILD)/%.c.o: $$(subst __PrEvDiR,..,$$*.c)
	@mkdir -p $(dir $@)
	$(CC) -MMD -MP -MF $(@:.o=.d) $(CFLAGS) -c -o $@ $<

$(BUILD)/%.cpp.o: $$(subst __PrEvDiR,..,$$*.cpp)
	@mkdir -p $(dir $@)
	$(CXX) -MMD -MP -MF $(@:.o=.d) $(CXXFLAGS) -c -o $@ $<

include $(wildcard $(DEPSFILES))
