import csv,sys,math,collections
D=collections.defaultdict(list)
for r in csv.reader(open(sys.argv[1])): D[r[1],r[0]].append([float(q) for q in r[3:11]]+[int(r[11]),r[13]])
w=lambda a:(a+180)%360-180
for (n,s),a in D.items():
    if n.startswith(('d_','grip')):
        T=[]
        for i in range(2,len(a)-2,1):
            dx,dz=a[i+1][0]-a[i-1][0],a[i+1][2]-a[i-1][2]
            if math.hypot(dx,dz)>.1: T.append((i,w(a[i][5]-math.degrees(math.atan2(dx,dz))),a[i][3]))
        if s=='S': print(n,s,'max slip %.0f'%max((abs(t[1]) for t in T),default=0),' | '.join('%d:%.0f@%.0f'%t for t in T[50:260:10]))
        else: print(n,s,'max slip %.0f'%max((abs(t[1]) for t in T),default=0),'end',['%.1f'%q for q in a[-1][:3]], 'len',len(a), 'slipping %d%%'%(100*sum(t[9]=='true' for t in a)/len(a)))
    else:
        y=[t[1]+60 for t in a]; air=[i for i,t in enumerate(a) if t[8]==0 and i>5]; top=max(range(len(a)),key=lambda i:y[i])
        print('%-10s %s top %.2f at x %.1f  air ticks %d  land x %.1f  km/h %.0f->%.0f pitch %.0f..%.0f end y %.2f'%(n,s,y[top],a[top][0],len(air),a[air[-1]][0] if air else 0,max(t[3] for t in a),a[-1][3],min(t[4] for t in a),max(t[4] for t in a),y[-1]))
