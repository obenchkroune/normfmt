/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   quoted_fields.c                                    :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: tester <tester@student.42.fr>              +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2025/01/01 00:00:00 by tester            #+#    #+#             */
/*   Updated: 2025/01/01 00:00:00 by tester           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

int  field_end(const char *text){
  int i; char quote;
  i=0;quote='\0';
  while(text[i]){
    if(text[i]=='\\'&&text[i+1]) i++;
    else if(quote&&text[i]==quote) quote='\0';
    else if(!quote&&(text[i]=='\''||text[i]=='"')) quote=text[i];
    else if(!quote&&text[i]==',') break;
    i++;
  }return(i);
}

int example_field_end(void){return(field_end("\"a,  b\\\" /*c*/\",'d//e',f"));}
