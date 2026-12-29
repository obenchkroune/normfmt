int bounded_sum(const int * values,int length,int ceiling)
{
    int total;
    int i;
    total=0;
    for (i = 0; i < length; i++) {
        if(values[i]>0) total+=values[i];
    }
    return (total>ceiling?ceiling:total);
}
