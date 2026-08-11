fetch('./catalog.json')
  .then((response) => response.json())
  .then((catalog) => {
    const root = document.querySelector('#catalog');
    root.replaceChildren();
    if (!catalog.skills.length) {
      const empty = document.createElement('p');
      empty.className = 'empty';
      empty.textContent = '暂时没有已审核发布的公开 Skill。';
      root.append(empty);
      return;
    }
    for (const skill of catalog.skills) {
      const card = document.createElement('article');
      card.className = 'card';
      const fields = [
        ['p', `${skill.domains.join(' / ')} · v${skill.version}`, 'meta'],
        ['h2', skill.title, ''],
        ['code', skill.slug, ''],
        ['p', skill.summary, ''],
        ['p', `许可证：${skill.license}`, 'meta'],
      ];
      for (const [tag, text, className] of fields) {
        const node = document.createElement(tag);
        node.textContent = text;
        node.className = className;
        card.append(node);
      }
      const links = document.createElement('div');
      links.className = 'links';
      for (const [url, label] of [[skill.source_url, '查看来源'], [skill.download_url, '下载 ZIP']]) {
        if (!url) continue;
        const link = document.createElement('a');
        link.href = url;
        link.textContent = label;
        links.append(link);
      }
      card.append(links);
      root.append(card);
    }
  })
  .catch(() => {
    document.querySelector('#catalog').textContent = '目录加载失败，请稍后重试。';
  });
