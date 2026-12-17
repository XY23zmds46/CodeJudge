#include <algorithm>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <vector>
#define CODEJUDGE_STRESS
#include "tasks/knapsack/solution.cpp"
#include "tasks/lower_bound/solution.cpp"
#include "tasks/lis/solution.cpp"
#include "tasks/dijkstra/solution.cpp"
#include "tasks/fenwick/solution.cpp"
struct Test
{
	std::string input,answer;
};
std::mt19937 rng;
int pick(int L,int R)
{
	return L+(int)(rng()%(R-L+1));
}
Test knapsack()
{
	std::ostringstream in;
	int n=pick(1,10),W=pick(1,25),best=0;
	in<<n<<' '<<W<<'\n';
	std::vector <int> w(n),v(n);
	for(int i=0;i<n;++i)
	{
		w[i]=pick(1,20);
		v[i]=pick(1,1000);
		in<<w[i]<<' '<<v[i]<<'\n';
	}
	for(int mask=0;mask<1<<n;++mask)
	{
		int weight=0,value=0;
		for(int i=0;i<n;++i)
			if(mask>>i&1)
			{
				weight+=w[i];
				value+=v[i];
			}
		if(weight<=W) best=std::max(best,value);
	}
	return {in.str(),std::to_string(best)};
}
Test lower_bound_case()
{
	std::ostringstream in;
	int n=pick(1,50),x=pick(-6,6),ans=0;
	std::vector <int> a(n);
	for(int &v:a)
	{
		v=pick(-5,5);
		if(v<x) ++ans;
	}
	std::sort(a.begin(),a.end());
	in<<n<<' '<<x<<'\n';
	for(int v:a)
		in<<v<<' ';
	return {in.str(),std::to_string(ans)};
}
Test lis()
{
	std::ostringstream in;
	int n=pick(1,40),best=1;
	std::vector <int> a(n),dp(n,1);
	in<<n<<'\n';
	for(int i=0;i<n;++i)
	{
		a[i]=pick(-8,8);
		in<<a[i]<<' ';
		for(int j=0;j<i;++j)
			if(a[j]<a[i]) dp[i]=std::max(dp[i],dp[j]+1);
		best=std::max(best,dp[i]);
	}
	return {in.str(),std::to_string(best)};
}
Test dijkstra()
{
	std::ostringstream in;
	int n=pick(1,10),m=pick(0,30);
	const long long Inf=1ll<<60;
	std::vector <std::vector <long long>> d(n,std::vector <long long>(n,Inf));
	in<<n<<' '<<m<<'\n';
	for(int i=0;i<n;++i)
		d[i][i]=0;
	for(int i=0;i<m;++i)
	{
		int u=pick(0,n-1),v=pick(0,n-1);
		long long w=pick(0,1)?pick(0,5):pick(0,1000000000);
		in<<u+1<<' '<<v+1<<' '<<w<<'\n';
		d[u][v]=std::min(d[u][v],w);
	}
	for(int k=0;k<n;++k)
		for(int i=0;i<n;++i)
			for(int j=0;j<n;++j)
				d[i][j]=std::min(d[i][j],d[i][k]+d[k][j]);
	return {in.str(),std::to_string(d[0][n-1]==Inf?-1:d[0][n-1])};
}
Test fenwick()
{
	std::ostringstream in,out;
	int n=pick(1,20),m=pick(1,60);
	std::vector <long long> a(n+1);
	in<<n<<' '<<m<<'\n';
	for(int i=1;i<=m;++i)
	{
		int p=pick(1,n);
		if(i<m&&pick(0,1))
		{
			int x=pick(-1000000000,1000000000);
			in<<"1 "<<p<<' '<<x<<'\n';
			a[p]+=x;
		}
		else
		{
			in<<"2 "<<p<<'\n';
			long long sum=0;
			for(int j=1;j<=p;++j)
				sum+=a[j];
			out<<sum<<'\n';
		}
	}
	return {in.str(),out.str()};
}
int main(int argc,char **argv)
{
	if(argc!=3&&argc!=4)
	{
		std::cerr<<"Usage: stress seed rounds [task]\n";
		return 2;
	}
	unsigned seed=std::stoul(argv[1]);
	int rounds=std::stoi(argv[2]);
	if(rounds<1) return 2;
	const std::string names[]={"knapsack","lower_bound","lis","dijkstra","fenwick"};
	Test (*generate[])()={knapsack,lower_bound_case,lis,dijkstra,fenwick};
	int count=0;
	for(int t=0;t<5;++t)
	{
		if(argc==4&&argv[3]!=names[t]) continue;
		for(int i=0;i<rounds;++i)
		{
			rng.seed(seed+i);
			Test test=generate[t]();
			std::istringstream in(test.input);
			std::ostringstream out;
			switch(t)
			{
				case 0:out<<solve_knapsack(in);break;
				case 1:out<<solve_lower_bound(in);break;
				case 2:out<<solve_lis(in);break;
				case 3:out<<solve_dijkstra(in);break;
				case 4:solve_fenwick(in,out);break;
			}
			if(test.answer!=out.str())
			{
				std::cerr<<names[t]<<" seed="<<seed+i<<"\nInput:\n"<<test.input<<"\nExpected:\n"<<test.answer<<"\nActual:\n"<<out.str()<<'\n';
				return 1;
			}
			++count;
		}
		std::cout<<names[t]<<" OK "<<rounds<<'\n';
	}
	if(!count) return 2;
	return 0;
}
