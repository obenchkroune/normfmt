static int square(int n){return (n*n);}
void map_values(int * values,int count,int (* transform)(int)) {
    int i;
    if(!transform) transform=&square;
    i=0;
    while(i<count){
        values[i]=transform(values[i]);
        i++;
    }
}
