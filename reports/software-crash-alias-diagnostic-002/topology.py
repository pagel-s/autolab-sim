"""Strict exact-builtin ALL-object reference graph, including atomic float identity."""
import hashlib,json,math
ALLOWED=(dict,list,tuple,str,int,float,bool,type(None))
def graph(value):
    nodes=[];seen={};active=set();counts={};aliases=0;container_aliases=0;cycles=[];references={};types={}
    def visit(item,path):
        nonlocal aliases,container_aliases
        typ=type(item)
        if typ not in ALLOWED:raise TypeError('Nonbuiltin fixture value at '+path+': '+repr(typ))
        name=typ.__name__;counts[name]=counts.get(name,0)+1;ident=id(item)
        references[ident]=references.get(ident,0)+1;types[ident]=name
        if ident in seen:
            aliases+=1;container_aliases+=int(typ in(dict,list,tuple))
            if ident in active:cycles.append(dict(path=path,node=seen[ident]))
            return ['ref',seen[ident]]
        index=len(nodes);seen[ident]=index;nodes.append(None)
        if typ in(dict,list,tuple):
            active.add(ident)
            if typ is dict:edges=[[visit(k,path+'.key'+str(i)),visit(v,path+'.value'+str(i))]for i,(k,v)in enumerate(item.items())]
            else:edges=[visit(v,path+'['+str(i)+']')for i,v in enumerate(item)]
            node=dict(type=name,edges=edges);active.remove(ident)
        elif typ is float:
            if not math.isfinite(item):raise ValueError('Nonfinite fixture value')
            node=dict(type=name,value=item.hex())
        else:node=dict(type=name,value=item)
        nodes[index]=node
        return ['ref',index]
    root=visit(value,'root');data=dict(root=root,nodes=nodes)
    raw=json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode();digest=hashlib.sha256(raw).hexdigest()
    histogram={}
    for ident,n in references.items():
        name=types[ident]
        if name in('dict','list','tuple'):continue
        row=histogram.setdefault(name,dict(unique_objects=0,references=0,aliased_objects=0));row['unique_objects']+=1;row['references']+=n;row['aliased_objects']+=int(n>1)
    return dict(strict_exact_builtin_types=True,graph_scope='All builtin object identity relationships, including atomic float aliases',
      full_identity_graph_sha256=digest,container_graph_sha256=digest,all_object_count=len(nodes),all_alias_references=aliases,
      container_count=sum(n['type']in('dict','list','tuple')for n in nodes),container_alias_references=container_aliases,
      cycles=cycles,encountered_type_counts=counts,scalar_identity_summary=histogram,graph=data)
