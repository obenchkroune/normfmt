/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   list_remove.c                                      :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: tester <tester@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2025/01/01 00:00:00 by tester            #+#    #+#             */
/*   Updated: 2025/01/01 00:00:00 by tester           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include <ifaddrs.h>

int list_remove(struct ifaddrs ** head,struct ifaddrs* target) {
    struct ifaddrs **link;
    if(!head|| !target) return(0);
    link=head;
    while(*link && *link!=target)
        link=&(*link)->ifa_next;
    if (!*link) return (0);
    *link=target->ifa_next; target->ifa_next=0;
    return(1);
}
