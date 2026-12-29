/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   line_wrap.c                                        :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: tester <tester@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2025/01/01 00:00:00 by tester            #+#    #+#             */
/*   Updated: 2025/01/01 00:00:00 by tester           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

int  fits_buffer(int capacity,int used,int payload,int padding){
  if(capacity<0||used<0||payload<0||padding<0)return(0);
  return(used<=capacity && payload<=capacity-used && padding<=capacity-used-payload);
}
