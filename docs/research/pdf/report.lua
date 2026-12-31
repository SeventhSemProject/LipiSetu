-- Put the wide gap matrix on a landscape page.
function Div(el)
  if el.classes:includes("matrix") then
    table.insert(el.content, 1, pandoc.RawBlock("latex", "\\begin{landscape}\\footnotesize"))
    table.insert(el.content, pandoc.RawBlock("latex", "\\end{landscape}"))
    return el
  end
end

-- Use the Nepali font for Devanagari words, and maths symbols for Greek letters.
function Str(el)
  local out, buf, nepali = pandoc.List(), {}, false
  local function flush()
    if #buf > 0 then
      local s = table.concat(buf)
      out:insert(nepali and pandoc.RawInline("latex", "{\\nepalifont " .. s .. "}") or pandoc.Str(s))
      buf = {}
    end
  end
  for _, c in utf8.codes(el.text) do
    local is_nepali = c >= 0x0900 and c <= 0x097F
    if is_nepali ~= nepali then
      flush()
      nepali = is_nepali
    end
    if c == 0x03C4 or c == 0x0394 then
      flush()
      out:insert(pandoc.Math("InlineMath", c == 0x03C4 and "\\tau" or "\\Delta"))
    else
      table.insert(buf, utf8.char(c))
    end
  end
  flush()
  return out
end
