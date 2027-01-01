#pragma once

#ifdef _WIN32
#include <stdio.h>
#include <stdlib.h>
#endif

#ifndef _PKSMCORE_LANG_FOLDER
#define _PKSMCORE_LANG_FOLDER ""
#endif

#ifndef _PKSMCORE_PERSONAL_FOLDER
#define _PKSMCORE_PERSONAL_FOLDER ""
#endif

#ifndef _PKSMCORE_GETLINE_FUNC
#ifdef _WIN32
// MinGW doesn't provide POSIX getline
inline long long gallerypackGetline(char** line, size_t* capacity, FILE* file)
{
    size_t length = 0;
    int c;
    while ((c = fgetc(file)) != EOF)
    {
        // Keep room for this character and the terminator
        if (length + 2 > *capacity)
        {
            const size_t newCapacity = *capacity < 64 ? 128 : *capacity * 2;
            char* newLine            = static_cast<char*>(realloc(*line, newCapacity));
            if (!newLine)
            {
                return -1;
            }
            *line     = newLine;
            *capacity = newCapacity;
        }
        (*line)[length++] = static_cast<char>(c);
        if (c == '\n')
        {
            break;
        }
    }
    if (length == 0)
    {
        return -1;
    }
    (*line)[length] = '\0';
    return static_cast<long long>(length);
}
#define _PKSMCORE_GETLINE_FUNC gallerypackGetline
#else
#define _PKSMCORE_GETLINE_FUNC getline
#endif
#endif

#ifndef _PKSMCORE_DISABLE_THREAD_SAFETY
#define _PKSMCORE_DISABLE_THREAD_SAFETY
#endif
