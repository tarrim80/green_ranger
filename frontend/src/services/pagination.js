export async function loadAllPages(fetchPage, pageSize = 100) {
  const items = [];
  let skip = 0;
  while (true) {
    const response = await fetchPage({ skip, limit: pageSize });
    const page = response.data;
    if (!Array.isArray(page)) throw new Error("Некорректный ответ списка");
    items.push(...page);
    if (page.length < pageSize) return items;
    skip += pageSize;
  }
}
