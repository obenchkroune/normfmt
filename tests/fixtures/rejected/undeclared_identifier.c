int sum_positive(const int *values, int count)
{
	int total = 0;
	int index = 0;

	while (index < count)
	{
		if (values[index] > 0)
			total += values[idx];
		index++;
	}
	return (total);
}
