#include "line_reader_config.h"

int valid_line_length(int length)
{
	return (length >= 0 && length <= MAX_LINE_LENGTH);
}
