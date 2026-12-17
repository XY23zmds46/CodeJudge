#include <algorithm>
#include <iostream>
#include <vector>
int solve_knapsack(std::istream &in)
{
	int n,W;
	in>>n>>W;
	std::vector <int> dp(W+1);
	for(int i=0;i<n;++i)
	{
		int w,v;
		in>>w>>v;
		for(int j=W;j>=w;--j)
			dp[j]=std::max(dp[j],dp[j-w]+v);
	}
	return dp[W];
}
#ifndef CODEJUDGE_STRESS
int main()
{
	std::ios::sync_with_stdio(false);
	std::cin.tie(nullptr);
	std::cout<<solve_knapsack(std::cin)<<'\n';
	return 0;
}
#endif
