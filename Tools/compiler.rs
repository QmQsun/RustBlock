use std::{collections::BTreeSet, env, fs};

fn host(s: &str) -> bool {
    s.len() < 254 && s.contains('.') && s.split('.').all(|label| {
        !label.is_empty() && label.len() <= 63 && !label.starts_with('-') &&
        !label.ends_with('-') && label.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
    })
}

fn quoted(s: &str) -> String {
    format!("\"{}\"", s.replace('\\', "\\\\").replace('"', "\\\""))
}

// Reject unsupported modifiers instead of silently broadening a block.
fn parse(line: &str) -> Option<(bool, String)> {
    let allow = line.starts_with("@@");
    let line = line.strip_prefix("@@").unwrap_or(line);
    let (filter, options) = line.split_once('$').unwrap_or((line, ""));
    if filter.contains('#') || filter.len() > 500 ||
        !filter.bytes().all(|b| b.is_ascii_graphic()) { return None; }
    let domain = filter.get(2..)?.split(['/', '^', ':']).next()?;
    if filter.starts_with("||") {
        if !host(domain) { return None; }
    } else if !filter.starts_with('/') || filter.ends_with('/') || !filter.contains(".js") || filter.contains('\\') {
        return None;
    }
    let mut fields = vec![format!("\"urlFilter\":{}", quoted(filter))];
    let mut types = BTreeSet::new();
    let mut excluded = BTreeSet::new();
    for opt in options.split(',') {
        match opt {
            "" => (),
            "third-party" | "3p" => fields.push("\"domainType\":\"thirdParty\"".into()),
            "~third-party" | "1p" => fields.push("\"domainType\":\"firstParty\"".into()),
            raw if matches!(raw.strip_prefix('~').unwrap_or(raw), "script" | "image" | "stylesheet" | "font" | "media" | "xmlhttprequest" |
            "subdocument" | "ping" | "websocket" | "other" | "object") => {
                let opt = raw.strip_prefix('~').unwrap_or(raw);
                let group = if raw.starts_with('~') { &mut excluded } else { &mut types };
                group.insert(quoted(if opt == "subdocument" { "sub_frame" } else { opt }));
            }
            _ if opt.starts_with("domain=") => {
                let mut yes = Vec::new();
                let mut no = Vec::new();
                for part in opt[7..].split('|') {
                    let h = part.strip_prefix('~').unwrap_or(part);
                    if !host(h) { return None; }
                    if part.starts_with('~') { no.push(quoted(h)); } else { yes.push(quoted(h)); }
                }
                for (key, list) in [("initiatorDomains",yes), ("excludedInitiatorDomains",no)] {
                    if !list.is_empty() { fields.push(format!("\"{key}\":[{}]",list.join(","))); }
                }
            }
            _ => return None,
        }
    }
    if !excluded.is_empty() {
        if !types.is_empty() { return None; }
        // A negated subresource option must never block top-level navigation.
        excluded.insert(quoted("main_frame"));
        fields.push(format!("\"excludedResourceTypes\":[{}]", excluded.into_iter().collect::<Vec<_>>().join(",")));
    }
    if !types.is_empty() {
        fields.push(format!("\"resourceTypes\":[{}]", types.into_iter().collect::<Vec<_>>().join(",")));
    }
    Some((allow, fields.join(",")))
}

fn reduce(hosts: &BTreeSet<String>) -> Vec<String> {
    // A requestDomains entry already includes every subdomain.
    hosts.iter().filter(|h| !h.match_indices('.').any(|(i,_)| hosts.contains(&h[i+1..])))
        .map(|h| quoted(h)).collect()
}

fn main() {
    let mut args = env::args().skip(1);
    let output = args.next().expect("output path");
    let supplemental = output.ends_with("light.json");
    let mut hosts = BTreeSet::new();
    let mut rules = BTreeSet::new();
    let mut lines = BTreeSet::new();
    for path in args {
        let content = fs::read_to_string(path).unwrap();
        lines.extend(content.lines().filter(|s| s.starts_with("||") || s.starts_with("@@||") || s.starts_with('/') || s.starts_with("@@/")).map(String::from));
    }
    let mut disabled = BTreeSet::new();
    for line in &lines {
        if let Some(key) = line.strip_suffix("$badfilter").or_else(||line.strip_suffix(",badfilter")) {
            disabled.insert(key);
        }
    }
    for line in &lines {
        if disabled.contains(line.as_str()) { continue; }
        if let Some(h) = line.strip_prefix("||").and_then(|v| v.strip_suffix('^')) {
            if host(h) { hosts.insert(h.to_ascii_lowercase()); continue; }
        }
        if supplemental { continue; }
        if let Some(rule) = parse(line) { rules.insert(rule); }
    }
    let hosts = reduce(&hosts);
    println!("{} domains, {} other network rules",hosts.len(),rules.len());
    // Batching shrinks the number of static rules charged against the browser quota.
    let scope = if supplemental { "\"domainType\":\"thirdParty\"," } else { "" };
    for chunk in hosts.chunks(16384) {
        rules.insert((false,format!("{scope}\"requestDomains\":[{}]",chunk.join(","))));
    }
    let out:Vec<_> = rules.into_iter().enumerate().map(|(i,(allow,cond))| {
        let (action,priority) = if allow { ("allow",2) } else { ("block",1) };
        format!(r#"{{"id":{},"priority":{priority},"action":{{"type":"{action}"}},"condition":{{{cond}}}}}"#,i+1)
    }).collect();
    assert!(!out.is_empty() && out.len() <= 30000);
    fs::write(output,format!("[\n{}\n]\n",out.join(",\n"))).unwrap();
}

#[test]
fn scope() {
    let negative = parse("||example.org^$~image,~subdocument").unwrap().1;
    assert!(negative.contains(r#""excludedResourceTypes":["image","main_frame","sub_frame"]"#));
    assert!(parse("||example.org^$~image,script").is_none());
    let names = ["a.org", "sub.a.org", "nota.org"].map(String::from);
    assert_eq!(reduce(&names.into_iter().collect()), [quoted("a.org"),quoted("nota.org")]);
    assert!(parse("||example.org^$redirect=noopjs").is_none());
    assert!(parse("||example.org^$domain=*.org").is_none());
    assert!(parse("||example.org^$script,domain=one.net|~two.net").unwrap().1.contains("excludedInitiatorDomains"));
    assert!(parse("@@||a.net/pixel$third-party").unwrap().0);
    assert!(!host("a..net") && !host("com") && host("ads.example.org"));
}
