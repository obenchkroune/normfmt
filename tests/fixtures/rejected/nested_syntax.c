int count_words(const char *text)
{
	int words = 0;

	while (*text)
	{
		if (*text != ' ')
		{
			words++;
			while (*text && *text != ' '
				text++;
		}
		else
			text++;
	}
	return (words);
}
