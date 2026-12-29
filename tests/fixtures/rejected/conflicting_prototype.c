int find_separator(const char *line, char separator);

const char *find_separator(const char *line, char separator)
{
	while (*line && *line != separator)
		line++;
	if (*line)
		return (line);
	return (0);
}
