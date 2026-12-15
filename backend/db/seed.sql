-- 仅限 python -m backend.db.init --test --seed。临时表 samples 由脚本载入。
DO $$ BEGIN
 IF right(current_database(), 5) <> '_test' THEN RAISE EXCEPTION 'test only'; END IF;
END $$;
INSERT INTO categories(name) VALUES ('测试·数据库'),('测试·检索') ON CONFLICT DO NOTHING;
INSERT INTO tags(name) VALUES ('测试·课程'),('测试·索引') ON CONFLICT DO NOTHING;
INSERT INTO documents(filename,title,category_id,file_bytes)
 SELECT s.filename, '测试·' || s.filename, c.id, s.body FROM samples s JOIN categories c
 ON c.name = CASE WHEN s.filename='index.pdf' THEN '测试·检索' ELSE '测试·数据库' END
 ON CONFLICT DO NOTHING;
INSERT INTO document_tags
 SELECT d.id,t.id FROM documents d JOIN samples s ON d.sha256=sha256(s.body)
 JOIN tags t ON t.name='测试·课程' OR (t.name='测试·索引' AND s.filename='index.pdf')
 ON CONFLICT DO NOTHING;
-- e1、e2、e3 是固定测试基向量，与模型无关。
INSERT INTO document_chunks(document_id,chunk_index,page_no,content,embedding)
 SELECT d.id,v.idx,v.page_no,v.body,
 (array_fill(0::real,ARRAY[v.axis-1]) || ARRAY[1::real] || array_fill(0::real,ARRAY[512-v.axis]))::vector
 FROM (VALUES
 ('database.txt',0,NULL,'【测试样本】数据库事务把多条写入组合成原子操作。出现异常时回滚。',1),
 ('index.pdf',0,1,'B-tree indexes help range queries.',2),
 ('index.pdf',1,2,'Cosine distance ranks vectors.',3)) v(filename,idx,page_no,body,axis)
 JOIN samples s ON s.filename=v.filename JOIN documents d ON d.sha256=sha256(s.body)
 ON CONFLICT DO NOTHING;
INSERT INTO search_history(query,mode,result_count)
 SELECT q,m,n FROM (VALUES ('测试·事务','keyword',1), ('测试·向量','semantic',2)) v(q,m,n)
 WHERE NOT EXISTS (SELECT 1 FROM search_history WHERE query=q AND mode=m);
