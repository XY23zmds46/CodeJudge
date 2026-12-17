#include <algorithm>
#include <iostream>
#include <vector>
int solve_lower_bound(std::istream &in)
{
	int n,x;
	in>>n>>x;
	std::vector <int> a(n);
	for(int &v:a)
		in>>v;
	int L=0,R=n;
	while(L<R)
	{
		int mid=L+R>>1;
		if(a[mid]<x) L=mid+1;
		else R=mid;
	}
	return L;
}
#ifndef CODEJUDGE_STRESS
int main()
{
	std::ios::sync_with_stdio(false);
	std::cin.tie(nullptr);
	std::cout<<solve_lower_bound(std::cin)<<'\n';
	return 0;
}
#endif
