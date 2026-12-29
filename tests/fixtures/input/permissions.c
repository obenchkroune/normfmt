/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   permissions.c                                      :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: tester <tester@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2025/01/01 00:00:00 by tester            #+#    #+#             */
/*   Updated: 2025/01/01 00:00:00 by tester           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

int can_access(unsigned int mode,int owner,int group,unsigned int request){
 unsigned int  mask;
 mask=mode&7u;
 if(owner||group){
   if(owner)mask=(mode>>6)&7u;
   else mask=(mode>>3)&7u;
 }
 if(request&~7u)return(0);
 return((mask&request)==request);
}
