/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   variables_6.c                                      :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: tester <tester@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2025/01/01 00:00:00 by tester            #+#    #+#             */
/*   Updated: 2025/01/01 00:00:00 by tester           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

int	box_area(const int *bounds)
{
	int	left;
	int	right;
	int	top;
	int	bottom;
	int	width;
	int	height;

	left = bounds[0];
	right = bounds[1];
	top = bounds[2];
	bottom = bounds[3];
	width = right - left;
	height = bottom - top;
	return (width * height);
}
