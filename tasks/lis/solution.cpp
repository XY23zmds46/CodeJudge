#include <algorithm>
#include <iostream>
#include <vector>
int solve_lis(std::istream &in)
{
	int n;
	in>>n;
	std::vector <int> tail;
	for(int i=0;i<n;++i)
	{
		int x;
		in>>x;
		auto pos=std::lower_bound(tail.begin(),tail.end(),x);
		if(pos==tail.end()) tail.push_back(x);
		else *pos=x;
	}
	return tail.size();
}
#ifndef CODEJUDGE_STRESS
int main()
{
	std::ios::sync_with_stdio(false);
	std::cin.tie(nullptr);
	std::cout<<solve_lis(std::cin)<<'\n';
	return 0;
}
#endif
