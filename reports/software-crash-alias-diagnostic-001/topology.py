"""Report-only strict builtin graph attestation; no application dependencies."""
import hashlib,json,math
ALLOWED=(dict,list,tuple,str,int,float,bool,type(None))
def graph(value):
    nodes=[];seen={};active=set();counts={};aliases=0;cycles=[];scalar_id_counts={};scalar_id_types={}
    def visit(item,path):
        nonlocal aliases
        typ=type(item)
        if typ not in ALLOWED:raise TypeError('Nonbuiltin fixture value at '+path+': '+repr(typ))
        name=typ.__name__;counts[name]=counts.get(name,0)+1
        if typ not in(dict,list,tuple):
            ident=id(item);scalar_id_counts[ident]=scalar_id_counts.get(ident,0)+1;scalar_id_types[ident]=name
            if typ is float:
                if not math.isfinite(item):raise ValueError('Nonfinite fixture value')
                return ['float',item.hex()]
            return [name,item]
        ident=id(item)
        if ident in seen:
            aliases+=1
            if ident in active:cycles.append(dict(path=path,node=seen[ident]))
            return ['ref',seen[ident]]
        index=len(nodes);seen[ident]=index;active.add(ident);nodes.append(None)
        if typ is dict:edges=[[visit(k,path+'.key'+str(i)),visit(v,path+'.value'+str(i))]for i,(k,v)in enumerate(item.items())]
        else:edges=[visit(v,path+'['+str(i)+']')for i,v in enumerate(item)]
        nodes[index]=dict(type=name,edges=edges);active.remove(ident)
        return ['ref',index]
    root=visit(value,'root');data=dict(root=root,nodes=nodes)
    raw=json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
    histogram={}
    for ident,n in scalar_id_counts.items():
        key=scalar_id_types[ident];histogram.setdefault(key,dict(unique_objects=0,references=0,aliased_objects=0));row=histogram[key]
        row['unique_objects']+=1;row['references']+=n;row['aliased_objects']+=int(n>1)
    return dict(strict_exact_builtin_types=True,container_graph_sha256=hashlib.sha256(raw).hexdigest(),container_count=len(nodes),container_alias_references=aliases,cycles=cycles,encountered_type_counts=counts,scalar_identity_summary=histogram,graph=data)
