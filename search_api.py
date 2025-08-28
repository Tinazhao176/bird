import os, json, re, io, tempfile
from typing import Dict, List, Optional, Tuple, Iterable
from fastapi import FastAPI, Query, Body, UploadFile, File, Request
from tablestore import OTSClient, Direction, Condition, RowExistenceExpectation, UpdateRowItem, INF_MAX, INF_MIN
from dotenv import load_dotenv
import logging
import oss2
from fastapi.middleware.cors import CORSMiddleware
logging.basicConfig(level=os.getenv('LOG_LEVEL','INFO'), format='%(asctime)s %(levelname)s %(message)s')

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"), override=True)

OTS_ENDPOINT = os.getenv("OTS_ENDPOINT")
OTS_AK = os.getenv("OTS_AK")
OTS_SK = os.getenv("OTS_SK")
OTS_INSTANCE = os.getenv("OTS_INSTANCE", "BirdTagInstance")
MEDIA_BUCKET = os.getenv("MEDIA_BUCKET", "birdtag-media")
OSS_REGION = os.getenv("OSS_REGION", "cn-hangzhou")
OSS_AK = OTS_AK  # 复用同一对 AK/SK （若不同可分开配置）
OSS_SK = OTS_SK
THUMB_BUCKET = os.getenv("THUMB_BUCKET", MEDIA_BUCKET)  # 允许缩略图单独桶
SIGN_URL = os.getenv("OSS_SIGN_URL", "0") == "1"  # 若桶为私有，可开启签名 URL
SIGN_EXPIRE = int(os.getenv("OSS_SIGN_EXPIRE", "3600"))  # 秒

required = {
    "OTS_ENDPOINT": OTS_ENDPOINT,
    "OTS_AK": OTS_AK,
    "OTS_SK": OTS_SK,
}
missing = [k for k,v in required.items() if not v]
if missing:
    raise RuntimeError(f"缺少必要环境变量: {', '.join(missing)} (请在 .env 中填写)")

client = OTSClient(OTS_ENDPOINT, OTS_AK, OTS_SK, OTS_INSTANCE)
logging.info(f"已连接 OTS 实例: {OTS_INSTANCE} @ {OTS_ENDPOINT}")

# 可选自动创建 tag_inverted 表（当环境变量 AUTO_CREATE_TABLE=1 时）
if os.getenv('AUTO_CREATE_TABLE') == '1':
    try:
        existing = set(client.list_table())
        if 'tag_inverted' not in existing:
            from tablestore import TableMeta, TableOptions, ReservedThroughput, CapacityUnit
            meta = TableMeta('tag_inverted', [('tag','STRING'),('oss_key','STRING')])
            table_options = TableOptions()
            throughput = ReservedThroughput(CapacityUnit(0,0))  # pay-per-use
            client.create_table(meta, table_options, throughput)
            logging.info('已自动创建表 tag_inverted')
    except Exception as e:
        logging.error(f'自动创建表失败: {e}')

# OSS 客户端（用于删除 / 获取对象）
_oss_auth = oss2.Auth(OSS_AK, OSS_SK)
_oss_endpoint = f"https://oss-{OSS_REGION}.aliyuncs.com"
bucket = oss2.Bucket(_oss_auth, _oss_endpoint, MEDIA_BUCKET)

app = FastAPI(title="BirdTag Search API (Real OTS)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173","http://127.0.0.1:5173","*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def _pk_to_dict(pk_seq):
    out = {}
    for col in pk_seq:
        # 可能是 tuple 或对象，处理长度>=2 的 tuple
        if isinstance(col, tuple):
            if len(col) >= 2:
                out[col[0]] = col[1]
        else:  # 尝试属性方式
            name = getattr(col, 'name', None)
            value = getattr(col, 'value', None)
            if name is not None:
                out[name] = value
    return out

def _attrs_to_dict(attr_seq):
    out = {}
    for col in attr_seq:
        if isinstance(col, tuple):
            if len(col) >= 2:
                out[col[0]] = col[1]
        else:
            name = getattr(col, 'name', None)
            value = getattr(col, 'value', None)
            if name is not None:
                out[name] = value
    return out

def build_url(oss_key: str) -> str:
    # 原图所在桶统一使用 MEDIA_BUCKET
    if SIGN_URL:
        try:
            return bucket.sign_url('GET', oss_key, SIGN_EXPIRE)
        except Exception:
            # 回退到公开 URL 形式
            pass
    return f"https://{MEDIA_BUCKET}.oss-{OSS_REGION}.aliyuncs.com/{oss_key}"

def build_thumb_url(thumb_key: str) -> str:
    # 缩略图可能在 THUMB_BUCKET
    if SIGN_URL:
        try:
            auth_bucket = bucket if THUMB_BUCKET == MEDIA_BUCKET else oss2.Bucket(_oss_auth, _oss_endpoint, THUMB_BUCKET)
            return auth_bucket.sign_url('GET', thumb_key, SIGN_EXPIRE)
        except Exception:
            pass
    target_bucket = MEDIA_BUCKET if THUMB_BUCKET == MEDIA_BUCKET else THUMB_BUCKET
    return f"https://{target_bucket}.oss-{OSS_REGION}.aliyuncs.com/{thumb_key}"

def build_record(oss_key: str) -> dict:
    """返回包含 original_url / thumbnail_url / keys 的记录 (不保证对象真实存在)。"""
    original_key = oss_key
    thumb_key = None
    if '-thumb' in oss_key:
        # 当前是缩略图，推导原图
        m = thumb_regex.match(oss_key)
        if m:
            original_key = m.group('prefix') + m.group('suffix')
        thumb_key = oss_key
    else:
        base, ext = os.path.splitext(oss_key)
        thumb_key = f"{base}-thumb{ext}"
    rec = {
        'original_key': original_key,
        'original_url': build_url(original_key),
        'thumbnail_key': thumb_key,
        'thumbnail_url': build_thumb_url(thumb_key) if thumb_key else None
    }
    return rec

def scan_one_tag(tag: str, min_count: int) -> set:
    res = set()
    # 使用 INF_MIN / INF_MAX 全范围扫描该 tag 下 oss_key
    start_pk = [('tag', tag), ('oss_key', INF_MIN)]
    end_pk   = [('tag', tag), ('oss_key', INF_MAX)]
    next_start = start_pk
    token = None
    while True:
        try:
            _, next_start_pk, rows, next_token = client.get_range(
                "tag_inverted",
                Direction.FORWARD,
                next_start,
                end_pk,
                columns_to_get=['count'],
                limit=100,
                token=token
            )
        except Exception as e:
            logging.error(f"get_range 失败 tag={tag} min={min_count}: {e}")
            break
        for r in rows:
            try:
                pk = _pk_to_dict(r.primary_key)
                attrs = _attrs_to_dict(r.attribute_columns)
                if attrs.get('count',0) >= min_count and 'oss_key' in pk:
                    res.add(pk['oss_key'])
            except Exception as e:
                logging.error(f"解析行出错: {e} raw_pk={r.primary_key} raw_attrs={r.attribute_columns}")
        if next_token:
            token = next_token
        elif next_start_pk:
            next_start = next_start_pk
            token = None
        else:
            break
    return res

@app.get('/debug/tag')
def debug_tag(tag: str, min_count: int = 1, limit: int = 20):
    """调试用：返回指定 tag 下前若干行的原始 oss_key 和 count (不做 AND 逻辑)。"""
    out = []
    start_pk = [('tag', tag), ('oss_key', INF_MIN)]
    end_pk   = [('tag', tag), ('oss_key', INF_MAX)]
    token=None
    next_start=start_pk
    fetched=0
    try:
        while fetched < limit:
            _, next_start_pk, rows, next_token = client.get_range(
                'tag_inverted', Direction.FORWARD, next_start, end_pk,
                columns_to_get=['count'], limit=min(limit-fetched,100), token=token
            )
            for r in rows:
                try:
                    pk = _pk_to_dict(r.primary_key)
                    attrs = _attrs_to_dict(r.attribute_columns)
                    out.append({'oss_key':pk.get('oss_key'), 'count':attrs.get('count')})
                except Exception as e:
                    out.append({'error':str(e),'raw_pk':repr(r.primary_key)})
                fetched +=1
                if fetched>=limit:
                    break
            if next_token:
                token=next_token
            elif next_start_pk:
                next_start=next_start_pk
                token=None
            else:
                break
    except Exception as e:
        logging.error(f'/debug/tag 读取失败: {e}')
        return {'code':500,'msg':str(e),'data':None}
    return {'code':0,'msg':'ok','data':{'tag':tag,'rows':out,'fetched':len(out)}}

def search_and(tag_map: Dict[str,int]):
    sets=[]
    for tag,cnt in tag_map.items():
        s = scan_one_tag(tag, cnt)
        if not s:
            return set()
        sets.append(s)
    out = sets[0]
    for s in sets[1:]:
        out = out.intersection(s)
        if not out:
            break
    return out

def _parse_dynamic_get(params: Dict[str,str]) -> Dict[str,int]:
    # 支持 tag=tagA&tag=tagB 和 tag1=tagA&count1=2 等混合
    tag_map: Dict[str,int] = {}
    # 多值 tag=
    multi_tags = params.get('tag')
    if isinstance(multi_tags, list):
        for t in multi_tags:
            tag_map[t] = max(tag_map.get(t, 0), 1)
    elif isinstance(multi_tags, str):
        tag_map[multi_tags] = max(tag_map.get(multi_tags, 0), 1)
    # tagN / countN
    pattern = re.compile(r'^tag(\d+)$')
    for k,v in params.items():
        m = pattern.match(k)
        if m:
            idx = m.group(1)
            tag = str(v)
            cnt = int(params.get(f'count{idx}', 1) or 1)
            if tag:
                tag_map[tag] = max(tag_map.get(tag, 0), cnt)
    return tag_map

@app.get("/search")
def search_get(request: Request, tag: Optional[List[str]] = Query(default=None)):
    # 收集所有查询参数（包括 tag1/count1 动态）
    params: Dict[str, List[str] | str] = {}
    for k in request.query_params.keys():
        vals = request.query_params.getlist(k)
        params[k] = vals if len(vals) > 1 else vals[0]
    if tag:
        params['tag'] = tag
    tag_map = _parse_dynamic_get(params)
    if not tag_map:
        return {"code":400,"msg":"no tags","data":None}
    keys = search_and(tag_map)
    sorted_keys = sorted(keys)
    records = [build_record(k) for k in sorted_keys]
    links = [r['original_url'] for r in records]  # 向后兼容
    return {"code":0,"msg":"ok","data":{"links":links,"items":records,"count":len(records),"tags":tag_map}}

@app.post("/search")
def search_post(payload: Dict = Body(..., example={
    "tags":{"crow":5,"sparrow":5}
})):
    tags = payload.get("tags")
    if not isinstance(tags, dict) or not tags:
        return {"code":400,"msg":"invalid tags","data":None}
    tag_map={}
    for k,v in tags.items():
        try:
            tag_map[k] = int(v)
        except:
            pass
    if not tag_map:
        return {"code":400,"msg":"no valid tags","data":None}
    keys = search_and(tag_map)
    sorted_keys = sorted(keys)
    records = [build_record(k) for k in sorted_keys]
    links = [r['original_url'] for r in records]
    return {"code":0,"msg":"ok","data":{"links":links,"items":records,"count":len(records),"tags":tag_map}}

@app.get("/ping")
def ping():
    return {"pong":True}

# ========== 缩略图 URL <-> 原图 / 视频 URL 解析假设 ==============
# 约定 thumbnail 对象 key: path/name-thumb.(png|jpg) 原图为 path/name.(png|jpg)
thumb_regex = re.compile(r'^(?P<prefix>.+?)(?:-thumb)(?P<suffix>\.[a-zA-Z0-9]+)$')

def _parse_bucket_and_key(url: str):
    # 形如 https://bucket.oss-region.aliyuncs.com/key
    m = re.match(r'^https://([^.]+)\.oss-([^.]+)\.aliyuncs\.com/(.+)$', url)
    if not m:
        return None, None, None
    return m.group(1), m.group(2), m.group(3)

def from_thumbnail_url(thumb_url: str) -> Optional[str]:
    # 支持两种形式：
    # 1) key 包含 -thumb 例如 images/bird1-thumb.jpg -> images/bird1.jpg
    # 2) key 位于 thumbnails/ 目录下无 -thumb，例如 thumbnails/bird1.jpg -> 假定原图为 去掉目录 前缀 或 换主桶
    bucket_name, region, key = _parse_bucket_and_key(thumb_url)
    if not bucket_name or not key:
        return None
    # -thumb 规则
    m = thumb_regex.match(key)
    if m:
        return m.group('prefix') + m.group('suffix')
    # thumbnails/ 目录规则：thumbnails/xxx.ext -> xxx.ext （原图与缩略图文件名相同）
    if key.startswith('thumbnails/'):
        return key[len('thumbnails/'):]  # 返回原图 key （不含目录）
    # 没匹配任何约定，返回 None
    return None

@app.post("/resolve-thumbnail")
def resolve_thumbnail(payload: Dict = Body(..., example={"thumbnail":"https://<thumb-bucket>.oss-cn-hangzhou.aliyuncs.com/thumbnails/bird1.jpg"})):
    thumb = payload.get('thumbnail')
    if not isinstance(thumb,str):
        return {"code":400,"msg":"thumbnail required","data":None}
    full_key = from_thumbnail_url(thumb)
    if not full_key:
        return {"code":404,"msg":"unresolvable","data":None}
    # 如果缩略图在单独桶且与 MEDIA_BUCKET 不同，原图默认在 MEDIA_BUCKET
    full_url = f"https://{MEDIA_BUCKET}.oss-{OSS_REGION}.aliyuncs.com/{full_key}"
    return {"code":0,"msg":"ok","data":{"full":full_url}}

# ========== 上传文件临时解析并按标签查询 ==============
def fake_detect_tags(file_bytes: bytes) -> Dict[str,int]:
    # TODO: 接入真实模型，目前示例: 根据文件内容中出现的简单单词统计
    text = file_bytes.decode('utf-8', errors='ignore').lower()
    counts: Dict[str,int] = {}
    for bird in ["crow","pigeon","sparrow","eagle","owl"]:
        c = text.count(bird)
        if c>0:
            counts[bird]=c
    return counts

@app.post("/search-by-file")
async def search_by_file(file: UploadFile = File(...)):
    data = await file.read()
    tag_map = fake_detect_tags(data)
    if not tag_map:
        return {"code":400,"msg":"no tags detected","data":None}
    keys = search_and(tag_map)
    sorted_keys = sorted(keys)
    records = [build_record(k) for k in sorted_keys]
    links = [r['original_url'] for r in records]
    return {"code":0,"msg":"ok","data":{"detected":tag_map,"links":links,"items":records,"count":len(records)}}

# ========== 标签增删（批量） ==============
def _update_tags_for_object(oss_key: str, operations: List[Tuple[str,int]], add: bool):
    # 数据表设计假设：主表 tag_inverted (tag, oss_key) -> count
    # 增删以单个 tag/oss_key 行为单位修改 count (>=0)
    for tag, delta in operations:
        # 先读取行
        pk = [('tag', tag), ('oss_key', oss_key)]
        consumed, return_row, row, next_token = client.get_row('tag_inverted', pk, columns_to_get=['count'])
        current = 0
        if row:
            attrs = dict(row.attribute_columns)
            current = int(attrs.get('count', 0))
        new_value = current + delta if add else max(0, current - delta)
        if new_value == 0:
            # 删除行
            try:
                condition = Condition(RowExistenceExpectation.IGNORE, None)
                client.delete_row('tag_inverted', pk, condition)
            except Exception as e:
                logging.warning(f"delete row failed {pk}: {e}")
        else:
            # upsert
            from tablestore import AttributeColumn
            condition = Condition(RowExistenceExpectation.IGNORE, None)
            primary_key = pk
            attribute_columns = [AttributeColumn('count', new_value)]
            client.put_row('tag_inverted', primary_key, attribute_columns, condition)

@app.post("/bulk-tag")
def bulk_tag(payload: Dict = Body(..., example={
    "url":["https://.../img1-thumb.png"],
    "operation":1,
    "tags":["crow,1","pigeon,2"]
})):
    urls = payload.get('url') or payload.get('urls')
    op = payload.get('operation')
    tags = payload.get('tags')
    if not isinstance(urls, list) or not urls:
        return {"code":400,"msg":"url list required","data":None}
    if op not in (0,1):
        return {"code":400,"msg":"operation must be 0 or 1","data":None}
    if not isinstance(tags, list) or not tags:
        return {"code":400,"msg":"tags required","data":None}
    parsed_ops: List[Tuple[str,int]] = []
    for item in tags:
        if not isinstance(item,str):
            continue
        parts = item.split(',')
        if len(parts)!=2:
            continue
        tag, cnt = parts[0].strip(), parts[1].strip()
        try:
            n = int(cnt)
            if n>0:
                parsed_ops.append((tag, n))
        except:
            continue
    if not parsed_ops:
        return {"code":400,"msg":"no valid tag ops","data":None}
    affected = []
    for u in urls:
        if not isinstance(u,str):
            continue
        if not u.startswith(f"https://{MEDIA_BUCKET}.oss-{OSS_REGION}.aliyuncs.com/"):
            continue
        oss_key = u.split(f".aliyuncs.com/")[-1]
        _update_tags_for_object(oss_key, parsed_ops, add= (op==1))
        affected.append(oss_key)
    return {"code":0,"msg":"ok","data":{"affected":affected,"ops":parsed_ops,"operation":op}}

# ========== 删除文件（含缩略图） ==============
def _derive_related_keys(oss_key: str) -> List[str]:
    keys = [oss_key]
    # 如果是原图（无 -thumb）则尝试添加缩略图；如果是缩略图则尝试添加原图
    if '-thumb' in oss_key:
        m = thumb_regex.match(oss_key)
        if m:
            keys.append(m.group('prefix') + m.group('suffix'))
    else:
        base, ext = os.path.splitext(oss_key)
        keys.append(f"{base}-thumb{ext}")
    return list(dict.fromkeys(keys))

def _delete_tags_for_key(oss_key: str):
    # 扫描所有 tag 下的该 oss_key 并删除行（范围扫描 tag_inverted by oss_key 需要二级索引，此处退化为遍历常见鸟 tag 列表或留空 TODO）
    # 简化：不实现全量 tag 清除，作业中可说明需要二级索引或反向表 (oss_key, tag)
    pass

@app.post("/delete-files")
def delete_files(payload: Dict = Body(..., example={"urls":["https://.../img1-thumb.png"]})):
    urls = payload.get('urls') or payload.get('url')
    if not isinstance(urls, list) or not urls:
        return {"code":400,"msg":"urls required","data":None}
    removed: List[str] = []
    for u in urls:
        if not isinstance(u,str):
            continue
        if not u.startswith(f"https://{MEDIA_BUCKET}.oss-{OSS_REGION}.aliyuncs.com/"):
            continue
        key = u.split('.aliyuncs.com/')[-1]
        for k in _derive_related_keys(key):
            try:
                bucket.delete_object(k)
                removed.append(k)
            except Exception as e:
                logging.warning(f"delete {k} failed: {e}")
    return {"code":0,"msg":"ok","data":{"removed":removed}}

if __name__ == "__main__":
    # 允许通过 `python search_api.py` 直接启动；优先读取 PORT 环境变量
    import uvicorn
    uvicorn.run(
        "search_api:app",  # 使用模块:变量 形式方便 reload
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=True
    )