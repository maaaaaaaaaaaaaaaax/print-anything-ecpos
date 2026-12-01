from printbot.ingest.errors import ConversionError
from printbot.kernel import Document, Frozen, Paragraph, Run, Source, TextSource


class Conversion(Frozen):
    document: Document


class PlainTextConverter:
    async def convert(self, source: Source) -> Conversion:
        if not isinstance(source, TextSource):
            raise ConversionError("plain text converter cannot handle this source")
        document = Document(blocks=(Paragraph(runs=(Run(text=source.text),)),))
        return Conversion(document=document)
