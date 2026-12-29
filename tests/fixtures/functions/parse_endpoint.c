/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   parse_endpoint.c                                   :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: tester <tester@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2025/01/01 00:00:00 by tester            #+#    #+#             */
/*   Updated: 2025/01/01 00:00:00 by tester           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

int	parse_endpoint(const char *text, unsigned char *address, int *port)
{
	int	i;
	int	value;
	int	part;
	int	start;

	if (!text || !address || !port)
		return (0);
	i = 0;
	part = 0;
	while (part < 4)
	{
		value = 0;
		start = i;
		while (text[i] >= '0' && text[i] <= '9')
		{
			value = value * 10 + text[i] - '0';
			if (value > 255 || i - start > 2)
				return (0);
			i++;
		}
		if (i == start)
			return (0);
		address[part] = value;
		if (part < 3 && text[i] != '.')
			return (0);
		if (part == 3 && text[i] != ':')
			return (0);
		part++;
		i++;
	}
	value = 0;
	while (text[i])
	{
		if (text[i] < '0' || text[i] > '9')
			return (0);
		value = value * 10 + text[i] - '0';
		if (value > 65535)
			return (0);
		i++;
	}
	if (!value)
		return (0);
	*port = value;
	return (1);
}
