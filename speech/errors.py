class Stop(Exception):

    def __init__(self,error, final=False):
        
        super().__init__(error)


        self.error=error
        self.final =final
