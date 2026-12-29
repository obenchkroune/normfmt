/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   parse_port.c                                       :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: tester <tester@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2025/01/01 00:00:00 by tester            #+#    #+#             */
/*   Updated: 2025/01/01 00:00:00 by tester           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

int	parse_port(const char *text, int *port)
{
	int	value;
	int	i;
	int	digit;

	if (!text || !port)
		return (0);
	i = 0;
	value = 0;
	while (text[i] == ' ' || text[i] == '\t')
		i++;
	if (!text[i])
		return (0);
	while (text[i])
	{
		digit = text[i] - '0';
		if (digit < 0 || digit > 9)
			return (0);
		value = value * 10 + digit;
		if (value > 65535)
			return (0);
		i++;
	}
	if (value == 0)
		return (0);
	*port = value;
	return (1);
}
