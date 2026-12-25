// ഡാറ്റ ഫോണിൽ സൂക്ഷിക്കുന്നില്ല; എപ്പോഴും സെർവറിൽ നിന്ന് എടുക്കുന്നു.
self.addEventListener("fetch", function (e) {
  if (e.request.mode !== "navigate") return;
  e.respondWith(fetch(e.request).catch(function () {
    return new Response('<!doctype html><html lang="ml"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><p style="font:18px sans-serif;padding:24px">ഇന്റർനെറ്റ് കണക്ഷൻ ഇല്ല. കണക്ഷൻ വന്നശേഷം വീണ്ടും ശ്രമിക്കുക.</p></html>', { headers: { "Content-Type": "text/html; charset=utf-8" } });
  }));
});
