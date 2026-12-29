/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   buffer_move.c                                      :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: tester <tester@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2025/01/01 00:00:00 by tester            #+#    #+#             */
/*   Updated: 2025/01/01 00:00:00 by tester           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include <stddef.h>
#include <stdint.h>

void* buffer_move(void* dst,const void *src,size_t count) {
    unsigned char* to;
    const unsigned char *from; size_t i;
    to=dst; from=src;
    if(to==from||!count) return(dst);
    if((uintptr_t) to>(uintptr_t) from){
        while(count) {
            count--; to[count]=from[count];
        }
        return(dst);
    }
    i=0;
    while(i<count){
        to[i]=from[i]; i++;
    }
    return (dst);
}
