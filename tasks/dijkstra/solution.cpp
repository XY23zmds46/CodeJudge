#include <algorithm>
#include <iostream>
#include <vector>
#include <functional>
#include <queue>
#include <utility>
long long solve_dijkstra(std::istream &in)
{
	int n,m;
	in>>n>>m;
	std::vector <std::vector <std::pair <int,int>>> edges(n+1);
	for(int i=0;i<m;++i)
	{
		int u,v,w;
		in>>u>>v>>w;
		edges[u].push_back({v,w});
	}
	using State=std::pair <long long,int>;
	std::priority_queue <State,std::vector <State>,std::greater <State>> q;
	std::vector <long long> dis(n+1,1ll<<60);
	dis[1]=0;
	q.push({0,1});
	while(!q.empty())
	{
		auto [d,u]=q.top();
		q.pop();
		if(d!=dis[u]) continue;
		if(u==n) return d;
		for(auto [v,w]:edges[u])
			if(d+w<dis[v])
			{
				dis[v]=d+w;
				q.push({dis[v],v});
			}
	}
	return -1;
}
#ifndef CODEJUDGE_STRESS
int main()
{
	std::ios::sync_with_stdio(false);
	std::cin.tie(nullptr);
	std::cout<<solve_dijkstra(std::cin)<<'\n';
	return 0;
}
#endif
