/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   parse_decimal.c                                    :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: tester <tester@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2025/01/01 00:00:00 by tester            #+#    #+#             */
/*   Updated: 2025/01/01 00:00:00 by tester           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include <limits.h>

static int read_digits(const char* text,int limit,int *out){
    int value;
    int digit;
    if(!*text) return (0);
    value=0;
    while(*text) {
        digit=*text++-'0';
        if(digit<0||digit>9||value<(limit+digit)/10) return(0);
        value=value*10-digit;
    }
    *out=value; return(1);
}
int parse_decimal(const char* text,int *out){
    int value;
    if(!text||!out) return(0);
    if(*text=='-') return(read_digits(text + 1, INT_MIN, out));
    if(*text=='+') text++;
    if(!read_digits(text, -INT_MAX, &value)) return(0);
    *out=-value;
    return(1);
}
