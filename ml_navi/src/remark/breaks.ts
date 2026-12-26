// 段落の中の1回の改行を、そのまま改行（<br>）として表示する remark プラグイン
type Node = { type: string; value?: string; children?: Node[] };

function splitLines(node: Node): Node[] {
  if (node.type !== 'text' || !node.value?.includes('\n')) {
    transform(node);
    return [node];
  }
  return node.value.split(/\r?\n/).flatMap((line, i) => {
    const text: Node[] = line ? [{ type: 'text', value: line }] : [];
    return i === 0 ? text : [{ type: 'break' }, ...text];
  });
}

function transform(node: Node): void {
  if (node.children) node.children = node.children.flatMap(splitLines);
}

export default function remarkBreaks() {
  return transform;
}
