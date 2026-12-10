import unittest, runpy
m=runpy.run_path('scripts/enrich-images.py')
class MetadataTests(unittest.TestCase):
    def test_variants(self):
        node={'@type':'ProductGroup','hasVariant':[{'@type':'Product','size':'44','image':'https://example.com/item.jpg','offers':{'availability':'https://schema.org/InStock','price':'49.99','priceCurrency':'EUR'}},{'@type':'Product','size':'42','offers':{'availability':'https://schema.org/OutOfStock','price':'49.99','priceCurrency':'EUR'}}]}
        variants=list(m['product_variants'](node))
        self.assertEqual([(v['size'],v['availability']) for v in variants],[('44','InStock'),('42','OutOfStock')])
        self.assertEqual(list(m['product_images'](node)),['https://example.com/item.jpg'])
    def test_aggregate_not_size_evidence(self):
        self.assertEqual(list(m['product_variants']({'@type':'Product','offers':{'availability':'InStock','price':20}})),[])
if __name__=='__main__': unittest.main()
