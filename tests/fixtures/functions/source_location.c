#include <stdio.h>

#define TRACE(name) fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #name)

int read_slot(const int * slots,int index,int count)
{
    if(index<0||index>=count) {
        TRACE(index < 0 || index >= count);
        return (-1);
    }
    return (slots[index]);
}
