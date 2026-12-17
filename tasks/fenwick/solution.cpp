#include <algorithm>
#include <iostream>
#include <vector>
void solve_fenwick(std::istream &in,std::ostream &out)
{
	int n,m;
	in>>n>>m;
	std::vector <long long> tree(n+1);
	while(m--)
	{
		int op,i;
		in>>op>>i;
		if(op==1)
		{
			int x;
			in>>x;
			for(;i<=n;i+=i&-i)
				tree[i]+=x;
		}
		else
		{
			long long sum=0;
			for(;i;i-=i&-i)
				sum+=tree[i];
			out<<sum<<'\n';
		}
	}
}
#ifndef CODEJUDGE_STRESS
int main()
{
	std::ios::sync_with_stdio(false);
	std::cin.tie(nullptr);
	solve_fenwick(std::cin,std::cout);
	return 0;
}
#endif
