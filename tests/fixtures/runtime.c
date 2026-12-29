/* Test driver only: link once with the inputs, once with formatted code. */
#include <assert.h>
#include <ifaddrs.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>

void *buffer_move(void *, const void *, size_t);
int fits_buffer(int, int, int, int);
int list_remove(struct ifaddrs **, struct ifaddrs *);
void map_values(int *, int, int (*)(int));
int parse_decimal(const char *, int *);
int can_access(unsigned int, int, int, unsigned int);
int field_end(const char *);
int example_field_end(void);
int bounded_sum(const int *, int, int);

static void check_buffer(void)
{
    for (size_t src = 0; src < 8; ++src)
    {
        for (size_t dst = 0; dst < 8; ++dst)
        {
            for (size_t n = 0; src + n <= 8 && dst + n <= 8; ++n)
            {
                char actual[] = "abcdefgh";
                char reference[] = "abcdefgh";

                memmove(reference + dst, reference + src, n);
                assert(buffer_move(actual + dst, actual + src, n) == actual + dst);
                assert(memcmp(actual, reference, sizeof(actual)) == 0);
            }
        }
    }
    assert(fits_buffer(128, 64, 60, 4));
    assert(!fits_buffer(128, 64, 60, 5));
    assert(!fits_buffer(INT_MAX, INT_MAX, 1, 0));
    assert(!fits_buffer(8, -1, 2, 3));
}

static void check_list(void)
{
    struct ifaddrs tail = {0};
    struct ifaddrs middle = {.ifa_next = &tail};
    struct ifaddrs first = {.ifa_next = &middle};
    struct ifaddrs *head = &first;

    assert(!list_remove(NULL, &middle));
    assert(list_remove(&head, &middle));
    assert(head == &first && first.ifa_next == &tail && !middle.ifa_next);
    assert(!list_remove(&head, &middle));
    assert(list_remove(&head, &first) && head == &tail);
    assert(list_remove(&head, &tail) && !head);
}

static void check_numbers(void)
{
    int value;
    char limit[64];

    snprintf(limit, sizeof(limit), "%d", INT_MIN);
    assert(parse_decimal(limit, &value) && value == INT_MIN);
    snprintf(limit, sizeof(limit), "%d", INT_MAX);
    assert(parse_decimal(limit, &value) && value == INT_MAX);
    snprintf(limit, sizeof(limit), "%u", (unsigned)INT_MAX + 1u);
    assert(!parse_decimal(limit, &value) && value == INT_MAX);
    assert(parse_decimal("+00042", &value) && value == 42);
    assert(!parse_decimal("42x", &value) && value == 42);
    assert(!parse_decimal("-", &value));
    assert(!parse_decimal(NULL, &value));
}

static int negate(int x)
{
    return -x;
}

int main(void)
{
    int values[] = {-3, 0, 4};

    check_buffer();
    check_list();
    check_numbers();
    assert(bounded_sum(values, 3, 3) == 3);
    map_values(values, 3, NULL);
    assert(values[0] == 9 && values[2] == 16);
    map_values(values, 3, negate);
    assert(values[0] == -9 && values[2] == -16);
    assert(can_access(0640, 1, 1, 6));
    assert(can_access(0640, 0, 1, 4));
    assert(!can_access(0640, 0, 0, 4));
    assert(!can_access(0777, 1, 0, 8));
    assert(field_end("abc\\,d,e") == 6);
    assert(field_end("'a,b',c") == 5);
    assert(field_end("") == 0);
    assert(example_field_end() == (int)strlen("\"a,  b\\\" /*c*/\""));
    return 0;
}
