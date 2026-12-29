/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   functions_6.c                                      :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: tester <tester@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2025/01/01 00:00:00 by tester            #+#    #+#             */
/*   Updated: 2025/01/01 00:00:00 by tester           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

int	is_digit(int c)
{
	return (c >= '0' && c <= '9');
}

int	is_upper(int c)
{
	return (c >= 'A' && c <= 'Z');
}

int	is_lower(int c)
{
	return (c >= 'a' && c <= 'z');
}

int	is_print(int c)
{
	return (c >= ' ' && c <= '~');
}

int	is_graph(int c)
{
	return (c >= '!' && c <= '~');
}

int	is_octal(int c)
{
	return (c >= '0' && c <= '7');
}
